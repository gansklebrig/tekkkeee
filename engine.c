/* Tekk-Maschine – Klang- und Takt-Kern (reines C, nur libm).
 *
 * 8 Spuren (Sample oder Synth), 16 Muster mit je bis zu 64 Schritten, Swing, Ratchets, Wahrscheinlichkeit, Slide,
 * Sidechain, Delay, Hall, Master-Filter, Stotter, Aufbau, Fill, Limiter, MIDI-Clock (Master und Slave), MIDI-Noten
 * rein und raus, Audio-Eingang mit Effekten.  Wird von maschine.py per ctypes geladen; alle Aufrufe kommen aus
 * dem Ton-Rückruf (ein Faden) – darum keine Sperren.
 *
 * Bauen:  gcc -O2 -fPIC -shared -o libtekk.so engine.c -lm
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define NT 8
#define NSTEP 64
#define NPAT 16
#define LANG_N 256                     /* längster Melodie-Bogen in Schritten (16 Takte, ab 1.44) */
#define ZW NT                          /* die zweite Stimme: eine neunte, unsichtbare Stimme hinter den acht Spuren (ab 1.44) */
#define NX 4                           /* Extra-Spuren (ab 1.101): vier weitere eigene Stimmen mit eigenem Klang und eigener Linie (extra.py) */
#define XW (NT + 1)                    /* … ihre Plätze in E.t: XW … XW + NX − 1 */
#define NV (NT + 1 + NX)               /* alle Stimmen mit Spur-Reglern */
#define NSAMP 4680                                    /* 0–4095 mitgeliefert, 4096–4415 eigene, 4416–4671 Mikro-Aufnahmen, 4672 Vorhören (Schnitt) */
#define NPEND 160
#define CH 256
#define PI 3.14159265358979f

enum { P_VOL, P_PAN, P_MUTE, P_DLY, P_REV, P_CUT, P_RES, P_DRIVE, P_DECAY, P_TUNE, P_SC, P_TYPE, P_WAVE, P_ENVMOD,
       P_FDECAY, P_GLIDE, P_OCT, P_MIDICH, P_SAMPLE, P_FAT, P_SUB, P_CHORD, P_REL, P_ACCENT, P_VAR, P_FX2, P_FOLGT, P_KEYREF, P_GRUND, P_TIEF, P_WOB, P_FAN, NP };
#define VOL_GRUND 0.8f                 /* Grundwert der Gesamt-Lautstärke: darunter wirkt sie hinter dem Mastering */
enum { G_BPM, G_SWING, G_VOL, G_DLY_TIME, G_DLY_FB, G_DLY_MIX, G_REV_SIZE, G_REV_MIX, G_REV_DAMP, G_FILTER, G_FRES,
       G_DRIVE, G_SC_TIME, G_IN_GAIN, G_IN_DLY, G_IN_REV, G_CLOCK_SRC, G_CLOCK_OUT, G_STUTTER, G_BREAKMASK, G_FILL,
       G_BUILD, G_ROOT, G_METRO, G_IN_MON, G_MIDI_TRACK, G_MIDI_CH, G_TRANSPOSE, G_REC, G_SOLOMASK, G_NOTES_OUT,
       G_SCALE, G_FOLGE_N, G_FOLGE_STEPS, G_FX2_ART, G_FX2_RATE, G_FX2_TIEFE, G_FX2_MIX, G_F0, G_F1, G_F2, G_F3, G_F4, G_F5, G_F6, G_F7, G_KICKSUB, G_KLEBER, G_LEBEN, G_IN_TUNE, G_IN_VOR, G_DLY_ART, NG };

typedef struct { uint8_t flags, vel; int8_t note; uint8_t len, prob, ratch; int8_t mt; } Step;   /* flags: 1 an, 2 slide · mt: Versatz in % eines Schritts */
typedef struct { uint32_t off; uint8_t len, d[3]; } MEv;
typedef struct { float ic1, ic2; } Svf;
typedef struct { double pos; float rate, gain, env, fade; int on, slot; float ton, tz; int ein; } SVoice;   /* ton, tz, ein: Leben in den Drums (ab 1.39) */
#define NLAGE 8
typedef struct { uint64_t at; uint8_t type, track, vel, flags; int8_t note; uint32_t serial; } Pend;

typedef struct {
    float p[NP];
    SVoice sv[2];
    /* Lagen: weitere Aufnahmen desselben Instruments in anderen Tonhöhen – je Ton spielt die nächstliegende */
    int nlage, lslot[NLAGE]; float lbasis[NLAGE], lgain[NLAGE];
    /* Synth */
    int active, gate, stage; uint32_t serial;
    float freq, ftarget, aenv, fenv, vel, acc; double ph[4], ph2[4], phs;
    Svf f; float g, k; int fcount; float cut_s, vol_s;
    float peak, lastmidi; int midinote;
    /* Klang-Feinschliff: Hochpass gegen Matsch unter Melodie und Fläche, Sub-Schicht unter Sample-Bässen, Glättung nach der Zerre */
    Svf hf; float subf, subph, subenv, zlp;
    double wph;                                              /* Wobble: Phase des Filter-LFOs (in Perioden) */
    float fan_x;                                             /* Filter-Anstieg (ab 1.14): wie weit die Filter-Hüllkurve schon offen ist */
    float lage_g, hoch_z;                                    /* Synth ab 1.46: Pegel-Ausgleich über die Lage (gleitend), Höhen-Abfall */
} Trk;

static struct {
    double sr; uint64_t frame;
    float g[NG]; Trk t[NV];                                  /* t[ZW] = zweite Stimme (ab 1.44), t[XW …] = Extra-Spuren (ab 1.101) */
    Step pat[NPAT][NT][NSTEP]; int plen[NPAT]; int tlen[NPAT][NT];
    const float *smp[NSAMP]; int slen[NSAMP];
    const float *mip[NSAMP][2]; int mlen[NSAMP][2];   /* je Klang: halbe und viertel Abtastrate, sauber gefiltert (gehören dem Aufrufer) */
    int playing, cur, queued, qart; double pos, inc; int64_t next_step, base, next_tick;
    Pend pend[NPEND];
    /* externe Clock */
    int ext_run, ext_first, ext_takt_da, ext_warte; int64_t ext_ticks, ext_takt; uint64_t ext_last; double ext_period; float ext_bpm;
    /* Effekte */
    float *dl, *dr; int dn, dw; float dlp[2], dhp[2];
    float *comb[2][4]; int cn[2][4], ci[2][4]; float cst[2][4]; float *ap[2][2]; int an[2][2], ai[2][2];
    Svf mf[2], bf[2]; float sc, lim, build; uint32_t rnd;
    float gx[2], gy[2];                                       /* Gleichanteil-Sperre am Ausgang (letzter Ein- und Ausgangswert je Seite) */
    float *st[2]; int stn, stw, st_on, st_len, st_pos, st_start;
    float metro; double metro_ph; float metro_f;
    float mpeak[2], inpeak, vorpeak; uint32_t trigmask;
    float rec[4][4]; int nrec;
    MEv *mo; int nmo, maxmo;
    float noise_lp; int pm; float limmin;
    float ks_t, ks_amp, ks_ph; int ks_on;          /* Sub-Schicht unter der Kick */
    float kdet, kgr, kmit;                         /* Kleber: Bus-Kompressor auf der Summe (kmit: mittlerer Pegel in dB) */ float fk_s, vol_s, drive_s; int glatt; int geheilt;
    int mute_q, seg; float shift;
    float fl[2048]; int flw; float ap_x[4], ap_y[4], fx_fb, fx_halt; int fx_n; double fx_ph; float fx_a, fx_d;
    /* Raum (ab 1.39): Vorverzögerung und zwei Allpässe vor dem Hall · Breite: ein gemeinsamer Verzögerungs-Weg für die Seite */
    float *rvz; int rvn, rvw; float *rdf[2]; int rdn[2], rdi[2];
    float *brz; int brn, brw; float *brap; int brapn, brapi; float br_hp;
    int64_t dl_k; int dl_z[NT];                                /* Leben in den Drums: Schritt und Zähler je Spur für den festen Zufall */
} E;

static inline float frand(void) { E.rnd ^= E.rnd << 13; E.rnd ^= E.rnd >> 17; E.rnd ^= E.rnd << 5; return (E.rnd & 0xFFFFFF) / 8388608.0f - 1.0f; }
/* log10 ohne Bibliothek (auch der WebAssembly-Bau der Handy-App kennt kein log10f): Exponent aus den Bits, Mantisse als Polynom –
   auf rund 0,0001 dB genau, für den Pegel-Fühler des Kompressors mehr als genug */
static inline float lg10(float x) {
    union { float f; uint32_t i; } u = { x };
    float e = (float)((int)((u.i >> 23) & 255) - 127);
    u.i = (u.i & 0x7FFFFFu) | 0x3F800000u;
    float m = u.f, y = (m - 1.0f) / (m + 1.0f), y2 = y * y;            /* log2(m) = 2/ln 2 · artanh(y) */
    return 0.30103f * (e + 2.8853901f * y * (1.0f + y2 * (0.33333333f + y2 * (0.2f + y2 * (0.14285714f + y2 * 0.11111111f)))));
}
static inline float sat(float x) { if (x > 3) return 1; if (x < -3) return -1; return x * (27 + x * x) / (27 + 9 * x * x); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline void svf_set(float cut, float res, float *g, float *k) {
    float fc = 30.0f * powf(2.0f, clampf(cut, 0, 1) * 9.5f);
    if (fc > 0.45f * E.sr) fc = 0.45f * E.sr;
    *g = tanf(PI * fc / E.sr); *k = 2.0f - 1.96f * clampf(res, 0, 1);
}
static inline float svf_lp(Svf *s, float in, float g, float k, float *hp) {
    float a1 = 1.0f / (1.0f + g * (g + k)), a2 = g * a1, a3 = g * a2;
    float v3 = in - s->ic2, v1 = a1 * s->ic1 + a2 * v3, v2 = s->ic2 + a2 * s->ic1 + a3 * v3;
    s->ic1 = 2 * v1 - s->ic1; s->ic2 = 2 * v2 - s->ic2;
    if (hp) *hp = in - k * v1 - v2;
    return v2;
}
static inline float blep(double t, double dt) {
    if (t < dt) { t /= dt; return (float)(t + t - t * t - 1.0); }
    if (t > 1.0 - dt) { t = (t - 1.0) / dt; return (float)(t * t + t + t + 1.0); }
    return 0;
}
static void mout(uint32_t off, int len, int a, int b, int c) {
    if (!E.mo || E.nmo >= E.maxmo) return;
    MEv *m = &E.mo[E.nmo++]; m->off = off; m->len = len; m->d[0] = a; m->d[1] = b; m->d[2] = c;
}
static void pend_add(uint64_t at, int type, int track, int note, int vel, int flags, uint32_t serial) {
    for (int i = 0; i < NPEND; i++) if (!E.pend[i].type) {
        Pend *p = &E.pend[i]; p->at = at; p->type = type; p->track = track; p->note = note; p->vel = vel;
        p->flags = flags; p->serial = serial; return;
    }
}

static const float CHORD[8][4] = { {0, -1, -1, -1}, {0, 3, 7, -1}, {0, 4, 7, -1}, {0, 3, 7, 10}, {0, 5, 7, -1},
                                   {0, 7, -1, -1}, {0, 12, -1, -1}, {0, 3, 7, 14} };

/* Ton (Halbtöne über dem Grundton) auf die Skala ziehen – abwärts zum nächsten Skalenton */
static int skala_ton(int n) {
    int maske = (int)E.g[G_SCALE];
    if (maske <= 0) return n;
    for (int d = 0; d < 12; d++) { int m = ((n - d) % 12 + 12) % 12; if (maske >> m & 1) return n - d; }
    return n;
}
/* 3 = „Akkord in der Leiter“ (ab 1.29, für Melodien): der Ton wandert Stufe für Stufe mit dem Akkord – der Grundton des Akkords nimmt
   den Platz des Grundtons ein, Terz bleibt Terz, Quinte bleibt Quinte, und alles bleibt in der Leiter (statt parallel zu
   verschieben und dann abzurunden, was Terzen über Dur-Akkorden zur Sekunde gegen den Bass machte). Chromatische Nebennoten
   behalten ihren Abstand. Liegt der Akkord nicht auf einer Stufe der Leiter (oder hat sie keine sieben Töne), wie bei 1. */
static int folge_diatonisch(int note, int sh) {
    int maske = (int)E.g[G_SCALE], st[12], n = 0;
    for (int i = 0; i < 12; i++) if (maske >> i & 1) st[n++] = i;
    int shm = ((sh % 12) + 12) % 12, ds = -1;
    for (int i = 0; i < n; i++) if (st[i] == shm) ds = i;
    if (n < 5 || n >= 12 || ds < 0) return sh ? skala_ton(note + sh) : note;
    int nn = skala_ton(note), nm = ((nn % 12) + 12) % 12, dn = 0;
    for (int i = 0; i < n; i++) if (st[i] == nm) dn = i;
    int d = dn + ds;
    return (nn - nm) + (sh - shm) + (d / n) * 12 + st[d % n] + (note - nn);
}
/* Was die Akkordfolge (und bei Samples die Tonart) gerade zum Ton einer Spur dazugibt */
static int folge_ton(int ti, int note) {
    Trk *t = &E.t[ti];
    if (t->p[P_FOLGT] < 0.5f) return note;
    int sh = (int)lrintf(E.shift);
    int dia = t->p[P_FOLGT] > 2.5f;
    if (t->p[P_TYPE] < 0.5f) {                                 /* Sample: Akkord + Abstand der Tonart zu der, in der es gewählt wurde */
        int d = (((int)E.g[G_ROOT] - 36 - (int)t->p[P_KEYREF]) % 12 + 18) % 12 - 6;
        if (dia) return (sh ? folge_diatonisch(note, sh) : note) + d;
        return note + (t->p[P_FOLGT] > 1.5f ? 0 : sh) + d;      /* 2 = nur der Tonart folgen, nicht den Akkorden */
    }
    if (dia) return sh ? folge_diatonisch(note, sh) : note;
    return sh ? skala_ton(note + sh) : note;
}

/* ===================== Regie: was aus einer Schleife ein fertiges Lied macht (ab 1.14) =====================
   Drei Dinge, die die Oberfläche (regie.py) an den Phrasen- und Teilgrenzen auslöst – die gespeicherten Muster bleiben dabei
   unberührt:
     Zusatzmuster  ein Fill (Wirbel, Tom-Lauf, Pause, Kick-Aussetzer …) überlagert für ein paar Schritte einzelne Spuren
     Regie-Klänge  Riser, Rauschfahne hoch/runter, Einschlag, Rückwärts-Becken, Becken, Bandstopp, Hall-Fahne – im Kern gerechnet
                   (keine Aufnahmen), sie laufen durch Hall, Echo und das Mastering wie alles andere
     Versätze      langsame Entwicklung: Filter, Resonanz, Hall, Echo, Panorama, Pegel und Dichte je Spur (Index NT = Summe) –
                   immer ZUSÄTZLICH zum Wert des Reglers: wer dreht, ändert die Grundlage, nichts springt zurück
   Alles, was von außen kommt, verankert sich am nächsten Taktanfang (plus Versatz in Schritten): so sitzt es auf den Schritt
   genau, auch wenn die Oberfläche ein paar Millisekunden später schickt. */
#define ZU_N 64
static struct { Step s[NT][ZU_N]; int maske, stumm, len, an; int64_t ab; } ZU;
enum { RV_CUT, RV_RES, RV_REV, RV_DLY, RV_PAN, RV_VOL, RV_DICHTE, RV_N };
static float rv_soll[NT + 1][RV_N], rv_ist[NT + 1][RV_N];
static const float RV_NEUTRAL[RV_N] = { 0, 0, 0, 0, 0, 1, 1 };
static const int RANG16[16] = { 0, 12, 4, 8, 2, 14, 6, 10, 1, 13, 5, 9, 3, 15, 7, 11 };   /* wie wichtig ein Schritt im Takt ist (0 = die Eins) */
enum { RK_AUS, RK_RISER, RK_RAUSCH_HOCH, RK_RAUSCH_RUNTER, RK_EINSCHLAG, RK_RUECKWAERTS, RK_BECKEN, RK_BANDSTOPP, RK_HALLFAHNE, RK_N };
#define NRK 6
typedef struct { int art, an; int64_t ab; int dauer; float st; double t, n; double ph[3]; float lp[2], env; Svf f[2]; uint32_t rnd; } RKlang;
static RKlang RK[NRK];
static struct { int an; double rp, n, t; } BAND;                  /* Bandstopp: Lesekopf im Stotter-Puffer, wird langsamer */
static float rk_hall = 0;                                         /* Hall-Fahne: wie viel der ganzen Mischung gerade in den Hall geht */
static int zu_still = 0, zu_still_vorher = 0;                                          /* Spuren, die gerade ganz still sind (auch was noch klingt, blendet aus) */

static void regie_neutral(void) {
    for (int t = 0; t <= NT; t++) for (int a = 0; a < RV_N; a++) rv_soll[t][a] = RV_NEUTRAL[a];
}
static void regie_leeren(void) {
    memset(&ZU, 0, sizeof(ZU)); memset(RK, 0, sizeof(RK)); memset(&BAND, 0, sizeof(BAND)); rk_hall = 0; zu_still = 0;
    regie_neutral();
    for (int t = 0; t <= NT; t++) for (int a = 0; a < RV_N; a++) rv_ist[t][a] = RV_NEUTRAL[a];
}
static inline float RV(int t, int a) { return rv_ist[t][a]; }
void tm_fx_aus(void);
static int64_t naechster_takt(void) {
    int64_t k = E.next_step, rel = ((k - E.base) % 16 + 16) % 16;
    return rel == 0 ? k : k + (16 - rel);
}
static inline uint32_t rk_zufall(uint32_t *r) { *r ^= *r << 13; *r ^= *r >> 17; *r ^= *r << 5; return *r; }
static inline float rk_rauschen(uint32_t *r) { return (rk_zufall(r) & 0xFFFFFF) / 8388608.0f - 1.0f; }

/* ---- Die Textur-Schicht (ab 1.67) --------------------------------------------------------------------------------
   Eine Schicht, die nie stehen bleibt: Rauschen durch drei langsam wandernde Resonanzen, dazu rückwärts gelesene Körner
   aus der Mischung selbst. Sie ist leise, trägt nie den Takt und füllt den Raum zwischen den Stimmen.

   WARUM HIER IM KERN UND NICHT ALS SPUR ODER ALS NEUNTE STIMME:
   Die acht Spuren sind vergeben, und eine neunte Spur geht nicht (acht Nummern-Tasten, acht Bits je Stumm-Maske,
   Projekt-Format). Die neunte, unsichtbare Stimme (E.t[ZW]) gehört seit 1.44 der zweiten Stimme. Vor allem aber:
   Spuren und Stimmen spielen SCHRITTE aus einem Muster von höchstens vier Takten – sie wiederholen sich also
   zwangsläufig. Gefordert ist das Gegenteil („über acht Minuten darf kein Abschnitt klingen wie ein früherer“), und
   das ist mit einem Muster grundsätzlich nicht zu haben. Darum ein eigener Weg; er ist klein, läuft nur, wenn er
   eingeschaltet ist (TX.an), und kostet im Leerlauf nichts.

   WAS HIER NICHT ENTSCHIEDEN WIRD: wie sich die Schicht bewegt. Das rechnet textur.py und schickt es ein paar Mal je
   Sekunde (tm_textur) – so gibt es für die Bewegung eine einzige Quelle, sie ist ohne Ton prüfbar, und dieselbe Saat
   gibt dieselbe Schicht. Der Kern glättet die Werte nur und macht daraus Klang. */
#define TX_SEK 3                                       /* so viele Sekunden Mischung stehen für die Körner bereit */
static struct {
    int an;
    float vol, farbe, korn, hall, breite, tief;        /* Soll (von tm_textur) */
    float v_s, f_s, k_s, b_s, t_s;                     /* Ist (geglättet – nichts springt) */
    float lage[3];
    Svf f[3]; float hp[2], lp[2];
    uint32_t rnd;
    float *ring; int rn, rw;                           /* Ring der Mischung (mono), für die rückwärts laufenden Reste */
    int rp, rlen, rzu, rpause;                         /* Korn: Startpunkt, Länge, Rest, Pause bis zum nächsten */
} TX;

/* an: 0 = aus · vol: Pegel (linear, winzig) · farbe/korn/hall/breite: 0 … 1 · l0–l2: Lage der drei Resonanzen (0 … 1)
   tief: Hochpass in Hz – unter dieser Frequenz gehört der Platz Kick und Bass (schliff.py setzt ihn je Stil) */
void tm_textur(int an, float vol, float farbe, float korn, float hall, float breite, float l0, float l1, float l2, float tief) {
    if (!(vol > -1.0f && vol < 1.0f)) return;
    TX.an = an ? 1 : 0;
    TX.vol = clampf(vol, 0.0f, 0.2f);
    TX.farbe = clampf(farbe, 0.02f, 0.98f);
    TX.korn = clampf(korn, 0.0f, 1.0f);
    TX.hall = clampf(hall, 0.0f, 1.0f);
    TX.breite = clampf(breite, 0.0f, 1.0f);
    TX.lage[0] = clampf(l0, 0.02f, 0.98f); TX.lage[1] = clampf(l1, 0.02f, 0.98f); TX.lage[2] = clampf(l2, 0.02f, 0.98f);
    TX.tief = clampf(tief, 40.0f, 600.0f);
}
void tm_textur_aus(void) { TX.an = 0; }

static void textur_schicht(int n, float *oL, float *oR, float *srv) {
    float sr = (float)E.sr;
    int lief = (TX.v_s > 1e-7f);
    if (!TX.an && !lief) {                                       /* aus und ausgeklungen: der Ring läuft trotzdem mit,
                                                                    damit das erste Korn nach dem Einschalten Stoff hat */
        if (TX.ring) for (int i = 0; i < n; i++) { TX.ring[TX.rw] = 0.5f * (oL[i] + oR[i]); if (++TX.rw >= TX.rn) TX.rw = 0; }
        return;
    }
    float ziel_v = TX.an ? TX.vol : 0.0f;
    float a = (float)n / (0.35f * sr); if (a > 1.0f) a = 1.0f;   /* alles gleitet in rund einer Drittelsekunde */
    TX.v_s += (ziel_v - TX.v_s) * a;
    TX.f_s += (TX.farbe - TX.f_s) * a;
    TX.k_s += (TX.korn - TX.k_s) * a;
    TX.b_s += (TX.breite - TX.b_s) * a;
    if (TX.t_s <= 0.0f) TX.t_s = TX.tief > 0 ? TX.tief : 220.0f;
    TX.t_s += (TX.tief - TX.t_s) * a;
    float g[3], k[3];
    for (int j = 0; j < 3; j++) {
        float c = clampf(TX.lage[j] + (TX.f_s - 0.5f) * 0.55f, 0.06f, 0.95f);
        svf_set(c, 0.86f, &g[j], &k[j]);                         /* schmal und klingend: die „wandernden Resonanzen“ */
    }
    float hpk = 1.0f - expf(-2.0f * PI * TX.t_s / sr);
    float korn_g = TX.k_s * 0.75f, rausch_g = 1.0f - 0.35f * TX.k_s;
    float breit = TX.b_s;
    float hallz = TX.hall;
    for (int i = 0; i < n; i++) {
        float mix = 0.5f * (oL[i] + oR[i]);
        /* --- Korn: ein Stück der Mischung von vor ein bis drei Sekunden, rückwärts gelesen und weich ein- und ausgeblendet --- */
        float korn = 0;
        if (TX.ring) {
            if (TX.rzu > 0) {
                int j = TX.rlen - TX.rzu;
                int idx = TX.rp - j; while (idx < 0) idx += TX.rn;
                float w = (float)j / (float)TX.rlen;
                korn = TX.ring[idx] * (w * (1.0f - w) * 4.0f);   /* Fenster: leise anfangen, leise aufhören – kein Knacks */
                TX.rzu--;
            } else if (--TX.rpause <= 0) {
                uint32_t z1 = rk_zufall(&TX.rnd), z2 = rk_zufall(&TX.rnd), z3 = rk_zufall(&TX.rnd);
                TX.rlen = (int)(sr * (0.22f + 1.05f * ((z1 & 0xFFFF) / 65536.0f)));
                int zurueck = (int)(sr * (0.9f + 1.6f * ((z2 & 0xFFFF) / 65536.0f)));
                TX.rp = TX.rw - zurueck; while (TX.rp < 0) TX.rp += TX.rn;
                TX.rzu = TX.rlen;
                TX.rpause = (int)(sr * (0.15f + 1.4f * ((z3 & 0xFFFF) / 65536.0f)));
            }
            TX.ring[TX.rw] = mix;
            if (++TX.rw >= TX.rn) TX.rw = 0;
        }
        float ein = frand() * 0.35f * rausch_g + korn * korn_g;
        TX.hp[0] += (ein - TX.hp[0]) * hpk;                      /* Hochpass: unten gehört der Platz Kick und Bass */
        float x = ein - TX.hp[0];
        float r0 = svf_lp(&TX.f[0], x, g[0], k[0], 0);
        float r1 = svf_lp(&TX.f[1], x, g[1], k[1], 0);
        float r2 = svf_lp(&TX.f[2], x, g[2], k[2], 0);
        float m = (r0 + r1) * 0.6f, se = r2 * breit * 0.6f;
        float gv = TX.v_s;
        float yl = (m + se) * gv, yr = (m - se) * gv;
        if (!(yl > -4.0f && yl < 4.0f)) { yl = 0; memset(TX.f, 0, sizeof(TX.f)); }
        if (!(yr > -4.0f && yr < 4.0f)) yr = 0;
        oL[i] += yl; oR[i] += yr;
        srv[i] += m * gv * hallz;
    }
}



/* Akkordfolge des B-Teils (ab 1.104, komposition.py): gilt ab dem nächsten Taktanfang statt der Folge des Tracks und beginnt dort mit
   ihrem ersten Akkord. n = 0: wieder die eigene Folge. */
typedef struct { int n, st, f[4]; } FolgeB;
static FolgeB fb_soll, fb_ist;
static int64_t fb_ab;
void tm_folge_b(int n, int st, int f0, int f1, int f2, int f3) {
    FolgeB a; memset(&a, 0, sizeof(a));
    if (n > 0 && n <= 4 && st > 0 && st <= 256) {
        a.n = n; a.st = st; a.f[0] = f0; a.f[1] = f1; a.f[2] = f2; a.f[3] = f3;
        for (int i = 0; i < 4; i++) { if (a.f[i] < -24) a.f[i] = -24; if (a.f[i] > 24) a.f[i] = 24; }
    }
    fb_soll = a;
    if (!E.playing) { fb_ist = a; fb_ab = 0; }
}

/* Zusatzmuster: maske = diese Spuren spielen statt ihres Musters die mitgeschickten Schritte (ein Schritt mit Kennung 4 lässt dort das
   Muster durch, einer ohne Kennung 1 schweigt), stumm = diese Spuren schweigen ganz.
   Beginnt am nächsten Taktanfang + ab Schritte, dauert len Schritte (höchstens 64). Ein neues ersetzt ein altes. */
void tm_zusatz(int maske, int stumm, int ab, int len, const Step *d) {
    if (!E.playing || len < 1 || ab < 0 || ab > 64) return;
    if (len > ZU_N) len = ZU_N;
    memset(ZU.s, 0, sizeof(ZU.s));
    if (d) for (int t = 0; t < NT; t++) if (maske >> t & 1) memcpy(ZU.s[t], d + t * ZU_N, sizeof(Step) * len);
    ZU.maske = maske & 255; ZU.stumm = stumm & 255; ZU.len = len; ZU.ab = naechster_takt() + ab; ZU.an = 1;
}
void tm_zusatz_aus(void) { ZU.an = 0; }
static inline int zu_drin(int64_t k) { return ZU.an && k >= ZU.ab && k < ZU.ab + ZU.len; }

/* Versatz für die langsame Entwicklung: spur 0–7 oder −1 (Summe); art siehe RV_…; der Kern gleitet weich dorthin */
void tm_regie_versatz(int spur, int art, float wert) {
    if (spur < -1 || spur >= NT || art < 0 || art >= RV_N || !(wert > -10.0f && wert < 10.0f)) return;
    int t = spur < 0 ? NT : spur;
    float a = -1, b = 1;
    if (art == RV_VOL) { a = 0; b = 2; } else if (art == RV_DICHTE) { a = 0; b = 1; }
    rv_soll[t][art] = clampf(wert, a, b);
}
/* Regie-Klang: beginnt am nächsten Taktanfang + ab Schritte, dauert dauer Schritte (Einschlag und Becken klingen von selbst aus) */
void tm_regie_klang(int art, int ab, int dauer, float staerke) {
    if (!E.playing || art <= RK_AUS || art >= RK_N || ab < 0 || ab > 256 || dauer < 1 || dauer > 512) return;
    int w = -1;
    for (int i = 0; i < NRK; i++) if (!RK[i].an) { w = i; break; }
    if (w < 0) return;                                                    /* alle belegt: lieber keiner als ein abgewürgter */
    RKlang *v = &RK[w];
    memset(v, 0, sizeof(*v));
    v->art = art; v->an = 1; v->ab = naechster_takt() + ab; v->dauer = dauer; v->st = clampf(staerke, 0, 1.5f);
    v->rnd = 0x9E3779B9u ^ (uint32_t)(w * 7919 + art * 104729 + (uint32_t)E.frame);
}
void tm_regie_aus(void) {                                                 /* alles ausblenden, Versätze zurück auf neutral */
    ZU.an = 0; zu_still = 0; TX.an = 0;
    for (int i = 0; i < NRK; i++) if (RK[i].an == 1) RK[i].an = 0; else if (RK[i].an == 2 && RK[i].n - RK[i].t > 0.02 * E.sr) RK[i].n = RK[i].t + 0.02 * E.sr;
    BAND.an = 0; regie_neutral(); tm_fx_aus();
}
/* im Takt: fällige Regie-Klänge starten (die Klang-Stücke enden genau an Schritt-Grenzen – sie beginnen also auf den Schritt) */
static void regie_schritt(int64_t k) {
    double stl = E.inc > 1e-9 ? 1.0 / E.inc : E.sr * 0.125;
    for (int i = 0; i < NRK; i++) {
        RKlang *v = &RK[i];
        if (v->an != 1) continue;
        if (k > v->ab) { v->an = 0; continue; }                            /* verpasst (Stop, Sprung): fällt aus */
        if (k < v->ab) continue;
        v->an = 2; v->t = 0; v->n = v->dauer * stl;
        if (v->art == RK_EINSCHLAG) v->n = 1.6 * E.sr;
        if (v->art == RK_BECKEN) v->n = 2.2 * E.sr;
        if (v->art == RK_BANDSTOPP) { BAND.an = 1; BAND.rp = E.stw; BAND.n = v->n; BAND.t = 0; }
    }
    if (ZU.an && k >= ZU.ab + ZU.len) { ZU.an = 0; zu_still = 0; }
}
/* die Regie-Klänge für n Rahmen in den Mix (und in Hall und Echo) */
static void regie_klaenge(int n, float *oL, float *oR, float *sd, float *srv) {
    float sr = E.sr;
    float hall = 0;
    for (int w = 0; w < NRK; w++) {
        RKlang *v = &RK[w];
        if (v->an != 2) continue;
        if (v->art == RK_BANDSTOPP) { v->t += n; if (v->t >= v->n) v->an = 0; continue; }
        if (v->art == RK_HALLFAHNE) {
            float x = (float)(v->t / (v->n > 1 ? v->n : 1));
            float e = x < 0.08f ? x / 0.08f : (1.0f - x) * (1.0f - x) * 1.18f;
            if (e > hall) hall = e * v->st;
            v->t += n; if (v->t >= v->n) v->an = 0;
            continue;
        }
        for (int i = 0; i < n; i++) {
            double tt = v->t;
            float x = (float)(tt / (v->n > 1 ? v->n : 1));
            if (x >= 1.0f) { v->an = 0; break; }
            float l = 0, r = 0, h = 0, se = 0, sh = 0;
            float na = rk_rauschen(&v->rnd), nb = rk_rauschen(&v->rnd);
            switch (v->art) {
            case RK_RISER: {                                               /* Ton, der über die Strecke zwei Oktaven steigt, Filter öffnet */
                float f = 110.0f * exp2f(2.2f * x * x);
                float g = 0.10f * v->st * x * sqrtf(x) * (x > 0.985f ? (1.0f - x) / 0.015f : 1.0f);
                for (int c = 0; c < 2; c++) { v->ph[c] += f * (c ? 1.007 : 0.993) / sr; if (v->ph[c] >= 1) v->ph[c] -= 1; }
                float s0 = (float)(2.0 * v->ph[0] - 1.0), s1 = (float)(2.0 * v->ph[1] - 1.0);
                if ((i & 15) == 0) { float gg, kk; svf_set(0.35f + 0.55f * x, 0.3f, &gg, &kk); v->lp[0] = gg; v->lp[1] = kk; }
                l = svf_lp(&v->f[0], s0, v->lp[0], v->lp[1], 0) * g; r = svf_lp(&v->f[1], s1, v->lp[0], v->lp[1], 0) * g;
                se = 0.5f; sh = 0.3f; break; }
            case RK_RAUSCH_HOCH: case RK_RAUSCH_RUNTER: {                   /* Rauschfahne: der Filter wandert hinauf (bzw. hinunter) */
                float y = v->art == RK_RAUSCH_HOCH ? x : 1.0f - x;
                float g = v->art == RK_RAUSCH_HOCH ? 0.13f * v->st * y * y * (x > 0.985f ? (1.0f - x) / 0.015f : 1.0f)
                                                   : 0.12f * v->st * (x < 0.02f ? x / 0.02f : 1.0f) * y * y;
                if ((i & 15) == 0) { float gg, kk; svf_set(0.3f + 0.62f * y, 0.45f, &gg, &kk); v->lp[0] = gg; v->lp[1] = kk; }
                { float lo = svf_lp(&v->f[0], na, v->lp[0], v->lp[1], &h); l = (na - h - lo) / v->lp[1] * g; }      /* Bandpass */
                { float lo = svf_lp(&v->f[1], nb, v->lp[0], v->lp[1], &h); r = (nb - h - lo) / v->lp[1] * g; }
                se = 0.25f; sh = 0.6f; break; }
            case RK_EINSCHLAG: {                                           /* Einschlag: tiefer Fall von 95 auf 34 Hz plus kurzer Knall */
                float ts = (float)(tt / sr);
                float f = 34.0f + 61.0f * expf(-ts / 0.09f);
                v->ph[0] += f / sr; if (v->ph[0] >= 1) v->ph[0] -= 1;
                float boom = sinf(2 * PI * (float)v->ph[0]) * expf(-ts / 0.42f) * (ts < 0.002f ? ts / 0.002f : 1.0f);
                v->lp[0] += (na - v->lp[0]) * 0.18f;
                float knall = v->lp[0] * expf(-ts / 0.05f);
                l = r = 0.34f * v->st * (boom + 0.7f * knall);
                sh = 0.35f; break; }
            case RK_RUECKWAERTS: {                                         /* Rückwärts-Becken: schwillt an, bricht genau auf der Eins ab */
                float g = 0.16f * v->st * x * x * x * (x > 0.99f ? (1.0f - x) / 0.01f : 1.0f);
                for (int c = 0; c < 3; c++) { v->ph[c] += (c == 0 ? 3271.0 : c == 1 ? 4919.0 : 6337.0) / sr; if (v->ph[c] >= 1) v->ph[c] -= 1; }
                float met = (v->ph[0] < 0.5 ? 1.0f : -1.0f) + (v->ph[1] < 0.5 ? 1.0f : -1.0f) + (v->ph[2] < 0.5 ? 1.0f : -1.0f);
                if (i == 0 && v->lp[0] == 0) { float gg, kk; svf_set(0.78f, 0.2f, &gg, &kk); v->lp[0] = gg; v->lp[1] = kk; }
                svf_lp(&v->f[0], na * 0.8f + 0.12f * met, v->lp[0], v->lp[1], &h); l = h * g;
                svf_lp(&v->f[1], nb * 0.8f + 0.12f * met, v->lp[0], v->lp[1], &h); r = h * g;
                sh = 0.5f; break; }
            case RK_BECKEN: {                                              /* Becken auf die Eins: Rauschen und Metall, klingt lang aus */
                float ts = (float)(tt / sr);
                for (int c = 0; c < 3; c++) { v->ph[c] += (c == 0 ? 3271.0 : c == 1 ? 4919.0 : 6337.0) / sr; if (v->ph[c] >= 1) v->ph[c] -= 1; }
                float met = (v->ph[0] < 0.5 ? 1.0f : -1.0f) + (v->ph[1] < 0.5 ? 1.0f : -1.0f) + (v->ph[2] < 0.5 ? 1.0f : -1.0f);
                float g = 0.2f * v->st * expf(-ts / 0.55f) * (ts < 0.001f ? ts / 0.001f : 1.0f);
                if (i == 0 && v->lp[0] == 0) { float gg, kk; svf_set(0.8f, 0.15f, &gg, &kk); v->lp[0] = gg; v->lp[1] = kk; }
                svf_lp(&v->f[0], na + 0.15f * met, v->lp[0], v->lp[1], &h); l = h * g;
                svf_lp(&v->f[1], nb + 0.15f * met, v->lp[0], v->lp[1], &h); r = h * g;
                sh = 0.3f; break; }
            default: break;
            }
            oL[i] += l; oR[i] += r; sd[i] += 0.5f * (l + r) * se; srv[i] += 0.5f * (l + r) * sh;
            v->t += 1.0;
        }
    }
    rk_hall += (hall - rk_hall) * (n / (0.05f * sr) < 1.0f ? n / (0.05f * sr) : 1.0f);
}
/* Versätze gleiten (rund 0,3 s) – nie ein Sprung */
static void regie_gleiten(int n) {
    float a = n / (0.3f * E.sr); if (a > 1) a = 1;
    for (int t = 0; t <= NT; t++) for (int k = 0; k < RV_N; k++) rv_ist[t][k] += (rv_soll[t][k] - rv_ist[t][k]) * a;
}

static uint32_t dl_saat(void);
/* ---- Leben in den Drums (ab 1.39) ----
   Snare, Hats und Percussion (Spur 1–3, nur Samples) klingen nie zweimal genau gleich – wie ein Schlagzeuger oder ein Sampler mit
   mehreren Aufnahmen je Schlag (Round-Robin): ein paar Cent höher oder tiefer, ein Hauch heller oder dunkler, minimal lauter oder
   leiser, der Anfang um Bruchteile einer Millisekunde versetzt. Dazu (je Stil, MA_DZEIT) ein kleiner Verzug im Timing.
   Kein echter Zufall: die Werte hängen nur an Saat, Spur, Schritt und Zähler – dieselbe Saat klingt bei jedem Abspielen gleich. */
static float dl_staerke(void);
static float dl_verzug(void);
static inline uint32_t dl_hash(int ti, uint32_t salz) {
    uint32_t h = dl_saat() * 0x9E3779B1u + (uint32_t)ti * 0x85EBCA6Bu + (uint32_t)E.dl_k * 0xC2B2AE35u + (uint32_t)E.dl_z[ti] * 0x27D4EB2Fu + salz * 0x165667B1u;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15;
    return h;
}
static inline float dl_pm(uint32_t h) { return (float)(h & 0xFFFF) / 32768.0f - 1.0f; }      /* −1 … 1 */

/* ---- eine Spur anschlagen ---- */
static void trig(int ti, int note, int vel, int slide, uint32_t off, int midi_abs) {
    Trk *t = &E.t[ti];
    note = note > 96 ? 96 : (note < -96 ? -96 : note);
    vel = vel > 127 ? 127 : (vel < 1 ? 1 : vel);
    float v = vel / 127.0f;
    E.trigmask |= 1u << ti;
    if (ti == 0) {
        E.sc = 1.0f;
        if (E.g[G_KICKSUB] > 0.001f) { E.ks_on = 1; E.ks_t = 0; E.ks_amp = (vel / 127.0f) * (vel / 127.0f); }
    }
    if (t->p[P_TYPE] < 0.5f) {                               /* Sample */
        int slot = (int)t->p[P_SAMPLE];
        if (slot < 0 || slot >= NSAMP || !E.smp[slot]) return;
        SVoice *a = &t->sv[0], *b = &t->sv[1];
        SVoice *n = (!a->on) ? a : (!b->on ? b : (a->pos > b->pos ? a : b));
        SVoice *o = (n == a) ? b : a;
        if (o->on && o->fade <= 0) o->fade = 1.0f;           /* alte Stimme kurz ausblenden */
        float halb = t->p[P_TUNE] + (midi_abs ? note - 60 : note), lg = 1.0f, beste = fabsf(halb);
        for (int i = 0; i < t->nlage; i++) {                 /* die Lage mit dem kürzesten Weg zum gewünschten Ton */
            int ls = t->lslot[i];
            float weg = fabsf(t->p[P_TUNE] + (midi_abs ? note - 60 : note) - t->lbasis[i]);
            if (ls >= 0 && ls < NSAMP && E.smp[ls] && weg < beste - 0.01f) {
                beste = weg; slot = ls; lg = t->lgain[i]; halb = t->p[P_TUNE] + (midi_abs ? note - 60 : note) - t->lbasis[i];
            }
        }
        n->on = 1; n->pos = 0; n->fade = 0; n->env = 1.0f; n->slot = slot; n->ton = 1.0f; n->tz = 0; n->ein = 8;
        float dl_g = 1.0f, dl = (ti >= 1 && ti <= 3) ? dl_staerke() : 0.0f;
        if (dl > 0.001f) {
            static const float CENT[4] = { 0, 4.0f, 14.0f, 6.0f }, LAUT[4] = { 0, 0.04f, 0.08f, 0.07f }, TON[4] = { 0, 0.08f, 0.2f, 0.18f };
            uint32_t h = dl_hash(ti, 1), h2 = dl_hash(ti, 2);
            halb += dl * CENT[ti] * 0.01f * dl_pm(h);
            dl_g = 1.0f + dl * LAUT[ti] * (vel >= 110 ? 0.5f : 1.0f) * dl_pm(h >> 16);
            n->ton = 1.0f - clampf(dl * TON[ti] * (0.5f + 0.5f * dl_pm(h2)), 0, 0.5f);
            int vor = (int)(dl * 0.0004f * (float)E.sr * (0.5f + 0.5f * dl_pm(h2 >> 16)));
            if (vor > 0 && vor < E.slen[slot] / 8) { n->pos = vor; n->ein = 0; }
            E.dl_z[ti]++;
        }
        n->rate = powf(2.0f, halb / 12.0f);
        /* Sub-Schicht: ein Sinus eine (oder zwei) Oktaven unter dem gespielten Ton, zwischen 30 und 62 Hz – nie im Einklang mit dem
           Grundton der Aufnahme (ein paar Cent daneben gäbe ein langsames Schweben). Kennt die Spur den Ton ihrer Aufnahme nicht: keine. */
        t->subf = 0;
        if (t->p[P_GRUND] > 1.0f) {
            float f0 = 440.0f * powf(2.0f, (t->p[P_GRUND] + t->p[P_TUNE] + (midi_abs ? note - 60 : note) - 69.0f) / 12.0f), fs = f0 * 0.5f;
            while (fs > 62.0f) fs *= 0.5f;
            if (fs >= 30.0f) t->subf = fs;
        }
        n->gain = dl_g * lg * v * v * (vel >= 110 ? 1.0f + 0.35f * t->p[P_ACCENT] : 1.0f);
    } else {                                                 /* Synth */
        float m = midi_abs ? note : E.g[G_ROOT] + E.g[G_TRANSPOSE] + note + 12.0f * t->p[P_OCT];
        m += t->p[P_TUNE];
        float f = 440.0f * powf(2.0f, (m - 69.0f) / 12.0f);
        /* nie über ein Fünftel der Abtastrate (9,6 kHz): höher gestimmt (hohe MIDI-Note + Oktave + Stimmung + Akkord) liefe die
           Welle schneller als die Abtastung – die Phase wüchse ohne Grenze und die Spur gäbe riesige Werte in die Summe */
        if (!(f < 0.2f * (float)E.sr)) f = 0.2f * (float)E.sr;
        if (f < 1.0f) f = 1.0f;
        t->ftarget = f; t->lastmidi = m;
        if (!(slide && t->gate && t->active)) {
            if (t->p[P_GLIDE] < 0.01f || !t->active) t->freq = f;
            t->acc = vel >= 110 ? t->p[P_ACCENT] : 0;
            t->fenv = 1.0f + 0.5f * t->acc; t->stage = 0; t->wph = 0;   /* neuer Anschlag: der Wobble beginnt offen */
            t->fan_x = 0;                                               /* (mit Filter-Anstieg öffnet die Hüllkurve langsam) */
            if (!t->active) { t->aenv = 0; }
        }
        t->gate = 1; t->active = 1; t->vel = 0.35f + 0.65f * v; t->serial++;
    }
    int ch = (int)t->p[P_MIDICH];
    if (ch > 0 && E.g[G_NOTES_OUT] > 0.5f) {
        int mn = t->p[P_TYPE] < 0.5f ? 36 + ti + (midi_abs ? 0 : note) : (int)(t->lastmidi + 0.5f);
        mn = mn < 0 ? 0 : (mn > 127 ? 127 : mn);
        if (t->midinote >= 0) mout(off, 3, 0x80 | (ch - 1), t->midinote, 0);
        mout(off, 3, 0x90 | (ch - 1), mn, vel < 1 ? 1 : vel); t->midinote = mn;
    }
}
static void release(int ti, uint32_t off) {
    Trk *t = &E.t[ti]; t->gate = 0;
    int ch = (int)t->p[P_MIDICH];
    if (t->midinote >= 0 && ch > 0) { mout(off, 3, 0x80 | (ch - 1), t->midinote, 0); }
    t->midinote = -1;
}

#define NLG (2 + NX)                                               /* Linien je Variation: Bogen, zweite Stimme, Extra-Spuren */
/* ===================== Lange Bögen und zweite Stimme (ab 1.44) =====================
   Bogen          Die Melodie (Spur 6, intern 5) eines Musters kann statt ihrer 64 Schritte eine lange Linie spielen: bis zu 256
                  Schritte (16 Takte), die das Muster überlagert (LG.s[m][0]). Das gespeicherte Muster bleibt, wie es ist – ohne
                  Bogen (Länge 0) klingt genau das, was immer klang. Die Stelle im Bogen zählt wie die Stelle im Muster: ab dem
                  Einsatz der Variation, über ihre Wiederholungen hinweg.
   Zweite Stimme  Eine neunte Stimme (E.t[ZW]) ohne eigene Spur: sie leiht sich den Klang der Melodie- oder der Akkord-Spur
                  (ZS.quelle; Akkord-Spur als Einzelton) und spielt ihre eigene Linie (LG.s[m][1]) – leiser, seitlich, in eigener
                  Lage. Sie schweigt, wenn die Melodie schweigt (stumm, Break, Solo, Fill).
   Was die Oberfläche schickt, während es spielt, gilt erst am Phrasenende (alle vier Takte ab Einsatz des Musters): so wechselt
   die Spielmethode taktgenau, nie mitten in der Figur, und klingende Töne laufen aus. Nichts hier wartet oder fordert Speicher an. */
static struct {
    Step s[NPAT][NLG][LANG_N]; int len[NPAT][NLG];                   /* gilt */
    Step v[NPAT][NLG][LANG_N]; int vlen[NPAT][NLG]; unsigned char vda[NPAT][NLG]; int vor;   /* vorgemerkt bis zum Phrasenende */
} LG;
/* Extra-Spuren (ab 1.101, extra.py)  Vier weitere Stimmen (E.t[XW + i]) mit eigenem Klang und allen Spur-Reglern (tm_set_p mit
   Spur 9 … 12) und eigener Linie je Variation (LG.s[m][2 + i]). Jede hat eine Leitspur (EX.leit): deren Regie-Versätze, Bus und
   Breite gelten auch für sie, und schweigt die Leitspur (stumm, Break, Solo, Stille vor dem Drop), schweigt sie mit. Welche
   gerade mitspielen, sagt eine Maske – sie gilt ab dem nächsten Taktanfang, so setzt eine Stimme nie mitten im Takt ein. Bit 7:
   die zweite Stimme pausiert, solange eine Extra-Melodie spielt (sonst wären es drei Melodien auf einmal). Eine Stimme, die
   gehen muss, klingt aus. Ist die Maske 0, rechnet der Kern nichts zusätzlich. */
static struct { int maske, soll, leit[NX]; } EX;
static double ex_energie[NX], ex_aktiv[NX];                       /* Mess-Zähler je Extra-Spur (wie sp_energie) */
/* eigener Klang (ab 1.54): slot < 0 = sie leiht sich den Klang der Quell-Spur (wie 1.44–1.47) */
static struct {
    int an, quelle, frei, welle; float gain, pan, okt, cut, hall, echo;
    int slot, nlage, lslot[NLAGE]; float tune, keyref, decay, rel, vol, lbasis[NLAGE], lgain[NLAGE];
} ZS;
static double zw_energie, zw_aktiv;                                /* Mess-Zähler der zweiten Stimme (wie sp_energie) */
static void lang_uebernehmen(void) {
    for (int p = 0; p < NPAT; p++) for (int st = 0; st < NLG; st++) if (LG.vda[p][st]) {
        int n = LG.vlen[p][st];
        if (n > 0) memcpy(LG.s[p][st], LG.v[p][st], sizeof(Step) * n);
        LG.len[p][st] = n; LG.vda[p][st] = 0;
    }
    LG.vor = 0;
}
void tm_set_lang(int p, int stimme, int len, const Step *d) {
    if (p < 0 || p >= NPAT || stimme < 0 || stimme >= NLG || len < 0 || len > LANG_N || (len > 0 && !d)) return;
    if (len > 0) memcpy(LG.v[p][stimme], d, sizeof(Step) * len);
    LG.vlen[p][stimme] = len; LG.vda[p][stimme] = 1; LG.vor = 1;
    if (!E.playing) lang_uebernehmen();
}
/* Zweite Stimme: an/aus, wessen Klang (5 Melodie · 6 Akkord-Spur), Pegel (Faktor auf den Pegel der Quelle), Panorama (−1 … 1),
   Lage (Oktaven), Filter-, Hall- und Echo-Versatz · frei: 1 = sie folgt den Akkorden nicht (Bordun: bleibt auf dem Ton der Tonart) ·
   welle: −1 wie die Quelle, sonst 0 Säge / 1 Rechteck / 2 Sinus (nur Synth-Klänge). Gilt sofort (es sind nur Regler – die Noten
   kommen über tm_set_lang). */
void tm_zweit(int an, int quelle, float gain, float pan, float okt, float cut, float hall, float echo, int frei, int welle) {
    if (!(gain > -1e6f && gain < 1e6f && pan > -1e6f && pan < 1e6f && okt > -1e6f && okt < 1e6f && cut > -1e6f && cut < 1e6f
          && hall > -1e6f && hall < 1e6f && echo > -1e6f && echo < 1e6f)) return;
    ZS.quelle = quelle == 6 ? 6 : 5; ZS.gain = clampf(gain, 0, 4.0f);   /* ab 1.54 bis 4: mit eigenem Klang ist es ein Faktor auf dessen Pegel */ ZS.pan = clampf(pan, -1, 1);
    ZS.okt = clampf(floorf(okt + 0.5f), -3, 3); ZS.cut = clampf(cut, -1, 1); ZS.hall = clampf(hall, -1, 1); ZS.echo = clampf(echo, -1, 1);
    ZS.frei = frei ? 1 : 0; ZS.welle = (welle >= 0 && welle <= 3) ? welle : -1;
    ZS.an = an ? 1 : 0;
}
/* Eigener Klang der zweiten Stimme (ab 1.54): statt sich den Klang der Melodie zu leihen, spielt sie ein eigenes Sample auf
   einem eigenen Platz im Kern – mit eigener Grundstimmung (samples/stimmung.json), eigenem Ausklang, eigenem Pegel und eigenen
   Lagen (weitere Aufnahmen desselben Instruments). slot < 0 = wieder geliehen.
   Es sind nur Zahlen: nichts wartet, nichts fordert Speicher an. Das Sample selbst kommt wie jedes andere über tm_sample auf
   seinen Platz (eigener Faden) – ein Tausch reißt den Ton nie ab, denn eine klingende Stimme hat ihren Platz schon gemerkt
   (SVoice.slot) und läuft darauf aus. */
void tm_zweit_klang(int slot, float tune, float keyref, float decay, float rel, float vol, int n, const int *slots, const float *basis, const float *gain) {
    if (!(tune > -72.0f && tune < 72.0f && decay >= 0.0f && decay <= 4.0f && rel >= 0.0f && rel <= 4.0f && vol > 0.0f && vol < 4.0f)) {
        ZS.slot = -1; ZS.nlage = 0; return;
    }
    ZS.tune = tune; ZS.keyref = clampf(keyref, 0, 11); ZS.decay = decay; ZS.rel = rel; ZS.vol = vol;
    ZS.slot = (slot >= 0 && slot < NSAMP) ? slot : -1;
    int m = 0;
    if (ZS.slot >= 0 && n > 0 && slots && basis) {
        if (n > NLAGE) n = NLAGE;
        for (int i = 0; i < n; i++) {
            if (slots[i] < 0 || slots[i] >= NSAMP || !(basis[i] > -60.0f && basis[i] < 60.0f)) continue;
            float g = gain ? gain[i] : 1.0f;
            ZS.lslot[m] = slots[i]; ZS.lbasis[m] = basis[i]; ZS.lgain[m] = (g > 0.25f && g < 4.0f) ? g : 1.0f; m++;
        }
    }
    ZS.nlage = m;
}
/* Extra-Spur i folgt der Leitspur leit (1 … 7) · Maske: Bit i = Extra-Spur i spielt, Bit 7 = die zweite Stimme pausiert */
void tm_extra(int i, int leit) { if (i >= 0 && i < NX && leit >= 1 && leit < NT) EX.leit[i] = leit; }
void tm_extra_maske(int maske, int gleich) {
    EX.soll = maske & (((1 << NX) - 1) | 128);
    if (gleich || !E.playing) EX.maske = EX.soll;
}
void tm_extra_energie(double *o) { for (int i = 0; i < NX; i++) { o[2 * i] = ex_energie[i]; o[2 * i + 1] = ex_aktiv[i]; ex_energie[i] = ex_aktiv[i] = 0; } }
void tm_lang_gleich(void) { if (LG.vor) lang_uebernehmen(); }    /* Vorgemerktes sofort (neues Projekt, Würfel-Übergang: wie die Schritte der Muster) */
void tm_zweit_energie(double *o) { o[0] = zw_energie; o[1] = zw_aktiv; zw_energie = zw_aktiv = 0; }
/* Die Regler der zweiten Stimme: die der Quelle, mit ihren eigenen Abweichungen (je Block und vor jedem Anschlag – ein paar
   Dutzend Zahlen kopieren). Sie folgt den Akkorden wie die Melodie, spielt immer einen einzelnen Ton und sendet kein MIDI. */
static void zw_regler(void) {
    Trk *q = &E.t[ZS.quelle], *z = &E.t[ZW];
    memcpy(z->p, q->p, sizeof(z->p));
    z->nlage = q->nlage; memcpy(z->lslot, q->lslot, sizeof(z->lslot)); memcpy(z->lbasis, q->lbasis, sizeof(z->lbasis)); memcpy(z->lgain, q->lgain, sizeof(z->lgain));
    z->p[P_VOL] = clampf(q->p[P_VOL] * ZS.gain, 0, 1.5f); z->p[P_PAN] = ZS.pan; z->p[P_MUTE] = 0; z->p[P_MIDICH] = 0;
    z->p[P_CHORD] = 0; z->p[P_WOB] = 0; z->p[P_SUB] = 0; z->p[P_VAR] = 0;
    float cut_basis = q->p[P_CUT];
    if (ZS.slot >= 0) {                                             /* eigener Klang (ab 1.54): eigenes Sample statt des geliehenen */
        z->p[P_TYPE] = 0; z->p[P_SAMPLE] = (float)ZS.slot; z->p[P_TUNE] = ZS.tune; z->p[P_KEYREF] = ZS.keyref;
        z->p[P_DECAY] = ZS.decay; z->p[P_REL] = ZS.rel; z->p[P_RES] = 0; z->p[P_DRIVE] = 0; z->p[P_FAT] = 0; z->p[P_GLIDE] = 0;
        z->p[P_VOL] = clampf(q->p[P_VOL] * ZS.vol * ZS.gain, 0, 1.5f);   /* am Fader der Melodie: was sie lauter macht, macht auch sie lauter */
        z->nlage = ZS.nlage;
        for (int i = 0; i < ZS.nlage; i++) { z->lslot[i] = ZS.lslot[i]; z->lbasis[i] = ZS.lbasis[i]; z->lgain[i] = ZS.lgain[i]; }
        cut_basis = 1.0f;                                           /* eine Aufnahme kommt offen – der Versatz schließt sie etwas */
    }
    if (z->p[P_TYPE] < 0.5f) z->p[P_TUNE] += 12.0f * ZS.okt; else z->p[P_OCT] += ZS.okt;
    z->p[P_CUT] = clampf(cut_basis + ZS.cut, 0.05f, 1.0f);
    z->p[P_REV] = clampf((ZS.slot >= 0 ? 0.0f : q->p[P_REV]) + ZS.hall, 0, 1);
    z->p[P_DLY] = clampf((ZS.slot >= 0 ? 0.0f : q->p[P_DLY]) + ZS.echo, 0, 1);
    z->p[P_FOLGT] = ZS.frei ? (z->p[P_TYPE] < 0.5f ? 2.0f : 0.0f) : (E.t[5].p[P_FOLGT] > 0.5f ? E.t[5].p[P_FOLGT] : 3.0f);
    if (ZS.welle >= 0 && z->p[P_TYPE] >= 0.5f) z->p[P_WAVE] = (float)ZS.welle;
    if (z->p[P_TIEF] < 140.0f) z->p[P_TIEF] = 140.0f;               /* unten bleibt Platz für Kick und Bass */
}

/* ---- ein Schritt des Musters ---- */
static void fire_step(int64_t k, uint32_t off) {
    double steplen = 1.0 / E.inc;
    /* Musterwechsel – wann, sagt die Art (tm_queue_art): 0 sofort (nächster Schritt), 1 nächster Schlag, 2 nächster Takt,
       3 Ende des Musters (bei langen Mustern spätestens nach zwei Takten; so wechselt die Lied-Kette – nie mitten in die Figur).
       Bei „sofort“ und „Schlag“ bleibt die Stelle im Takt erhalten (phasenrichtig): das neue Muster setzt an derselben Stelle
       seines ersten Takts ein. Klingende Stimmen laufen einfach aus – nichts wird abgeschnitten, also kein Knacks. */
    if (E.queued >= 0) {
        int64_t r0 = k - E.base; int im_takt = (int)(((r0 % 16) + 16) % 16), jetzt = 0;
        if (E.qart == 0) jetzt = 1;
        else if (E.qart == 1) jetzt = (im_takt % 4) == 0;
        else if (E.qart == 2) jetzt = im_takt == 0;
        else { int pl = E.plen[E.cur] > 0 ? E.plen[E.cur] : 16; if (pl > 32) pl = 32; if (pl % 16) pl = 16; jetzt = ((r0 % pl) + pl) % pl == 0; }
        if (jetzt) { E.cur = E.queued; E.queued = -1; E.base = k - im_takt; }
    }
    if (k < E.base) E.base = k - ((k % 16) + 16) % 16;        /* Position sprang zurück (fremde Clock): Musteranfang neu legen */
    if (k - E.base > 1000000) E.base = k - ((k - E.base) % LANG_N);  /* nach sehr langem Lauf: Zähler klein halten (ein Vielfaches von 64) */
    int rel = (int)(k - E.base);
    if (LG.vor && (rel % 64) == 0) lang_uebernehmen();        /* Bogen/zweite Stimme: Vorgemerktes gilt ab dem Phrasenende */
    if ((rel % 16) == 0) EX.maske = EX.soll;                   /* Extra-Spuren kommen und gehen am Taktanfang */
    if (E.mute_q >= 0 && (rel % 16) == 0) {                    /* Stumm-Szene: genau auf dem Taktanfang umschalten */
        for (int i = 0; i < NT; i++) E.t[i].p[P_MUTE] = (E.mute_q >> i & 1) ? 1.0f : 0.0f;
        E.mute_q = -1;
    }
    {                                                          /* Akkordfolge: welcher Abschnitt läuft, welcher Versatz gilt */
        int n = (int)E.g[G_FOLGE_N], st = (int)E.g[G_FOLGE_STEPS];
        if (n < 1 || st < 1) { E.seg = 0; E.shift = 0; }
        else { if (n > 8) n = 8; E.seg = (int)((k % ((int64_t)n * st)) / st); E.shift = E.g[G_F0 + E.seg]; }
        int neu = fb_soll.n != fb_ist.n || fb_soll.st != fb_ist.st;
        for (int i = 0; i < 4; i++) neu |= fb_soll.f[i] != fb_ist.f[i];
        if ((rel % 16) == 0 && neu) { fb_ist = fb_soll; fb_ab = k; }
        if (fb_ist.n > 0 && k >= fb_ab) { E.seg = (int)(((k - fb_ab) % ((int64_t)fb_ist.n * fb_ist.st)) / fb_ist.st); E.shift = (float)fb_ist.f[E.seg]; }
    }
    int brk = (int)E.g[G_BREAKMASK], solo = (int)E.g[G_SOLOMASK];
    if (E.g[G_METRO] > 0.5f && (rel % 4) == 0) { E.metro = 1.0f; E.metro_f = (rel % 16) == 0 ? 1760 : 1320; }
    regie_schritt(k);
    E.dl_k = k; for (int i = 0; i < NT; i++) E.dl_z[i] = 0;
    float dl_zeit = dl_verzug();      /* Leben in den Drums: größter Verzug in Werten */
    int zu_jetzt = zu_drin(k), zu_dann = zu_drin(k + 1);
    zu_still = 0;
    if (zu_jetzt) for (int ti = 0; ti < NT; ti++)
        if ((ZU.stumm >> ti & 1) || ((ZU.maske >> ti & 1) && (ZU.s[ti][k - ZU.ab].flags & 8))) zu_still |= 1 << ti;
    for (int ti = 0; ti < NT; ti++) {
        Trk *t = &E.t[ti];
        int len = E.tlen[E.cur][ti] > 0 ? E.tlen[E.cur][ti] : E.plen[E.cur];
        if (len < 1) len = 16;
        Step *pp = E.pat[E.cur][ti];
        if (ti == 5 && LG.len[E.cur][0] > 0) { pp = LG.s[E.cur][0]; len = LG.len[E.cur][0]; }   /* langer Bogen statt der Melodie des Musters */
        int idx = rel % len;
        Step *s = &pp[idx];
        int zu_spur = zu_jetzt && (ZU.maske >> ti & 1) && !(ZU.s[ti][k - ZU.ab].flags & 4);
        if (zu_spur) s = &ZU.s[ti][k - ZU.ab];                 /* Zusatzmuster (Fill) statt des Musters (Kennung 4 = hier das Muster durchlassen) */
        {                                                      /* der nächste Schritt will früher kommen (Versatz < 0)? dann von hier aus einplanen */
            Step *f = &pp[(idx + 1) % len];
            if (zu_dann && (ZU.maske >> ti & 1) && !(ZU.s[ti][k + 1 - ZU.ab].flags & 4)) f = &ZU.s[ti][k + 1 - ZU.ab];
            int stumm_f = t->p[P_MUTE] > 0.5f || (brk >> ti & 1) || (solo && !(solo >> ti & 1)) || (zu_dann && (ZU.stumm >> ti & 1));
            if ((f->flags & 1) && f->mt < 0 && !stumm_f && (f->prob >= 100 || (frand() * 50 + 50) <= f->prob))
                pend_add(E.frame + off + (uint64_t)(steplen * (100 + (f->mt < -90 ? -90 : f->mt)) / 100.0), 1, ti, folge_ton(ti, f->note), f->vel, f->flags & 2, 0);
        }
        int on = (s->flags & 1) && s->mt >= 0, vel = s->vel, ratch = s->ratch < 1 ? 1 : s->ratch;
        int stumm = t->p[P_MUTE] > 0.5f || (brk >> ti & 1) || (solo && !(solo >> ti & 1)) || (zu_jetzt && (ZU.stumm >> ti & 1));
        int sample = t->p[P_TYPE] < 0.5f;
        if (on && s->prob < 100 && (frand() * 50 + 50) > s->prob) on = 0;
        {                                                      /* Regie-Dichte: die unwichtigen Schritte zuerst weglassen (Akzente bleiben) */
            float dd = rv_soll[ti][RV_DICHTE];
            if (on && dd < 0.999f && vel < 110 && !zu_spur && RANG16[idx & 15] >= (int)(dd * 16.0f + 0.5f)) on = 0;
        }
        if (E.g[G_FILL] > 0.5f && sample && ti > 0) {          /* Fill: Wirbel auf den Schlagzeug-Spuren */
            if (on) { if (frand() > 0.2f) ratch = 2 + (frand() > 0.5f); }
            else if (frand() > 0.45f) { on = 1; vel = 70 + (int)(25 * frand()); }
        }
        if (E.g[G_BUILD] > 0.5f && ti == 1) {                  /* Aufbau: Snare-Wirbel wird dichter */
            float b = E.build; int tei = b < 0.33f ? 4 : (b < 0.66f ? 2 : 1);
            if ((rel % tei) == 0) { on = 1; vel = 60 + (int)(60 * b); ratch = b > 0.85f ? 2 : 1; }
        }
        int note = folge_ton(ti, s->note);
        float var = t->p[P_VAR];
        if (var > 0.01f && !stumm) {                           /* „Lebendig“: kleine Zufälle, damit nichts starr klingt */
            float a = frand() * 0.5f + 0.5f, b = frand() * 0.5f + 0.5f;
            if (on && vel < 110 && a < var * 0.2f) on = 0;
            else if (on && a > 1.0f - var * 0.14f) ratch = ratch < 2 ? 2 : ratch;
            else if (!on && sample && ti > 0 && (rel & 1) && a < var * 0.1f) { on = 1; vel = 52; note = 0; }
            if (on) {
                int v2 = vel + (int)(frand() * var * 16.0f);
                vel = vel >= 110 ? (v2 < 110 ? 110 : (v2 > 127 ? 127 : v2)) : (v2 < 20 ? 20 : (v2 > 109 ? 109 : v2));
                if (!sample && b < var * 0.1f) note += 12;
            }
        }
        if (!on || stumm) continue;
        int slide = (s->flags & 2) != 0;
        /* Leben in den Drums: Snare, Hats und Percussion kommen einen Hauch später (0 … dl_zeit, fest je Saat und Schritt) – die Kick
           und alles Tonale bleiben genau; Akzente nur halb so weit */
        uint64_t spaet = 0;
        if (dl_zeit >= 1.0f && sample && ti >= 1 && ti <= 3) spaet = (uint64_t)(dl_zeit * (vel >= 110 ? 0.25f : 0.5f) * (1.0f + dl_pm(dl_hash(ti, 3))));
        if (s->mt > 0 || spaet > 0) pend_add(E.frame + off + spaet + (uint64_t)(s->mt > 0 ? steplen * (s->mt > 90 ? 90 : s->mt) / 100.0 : 0.0), 1, ti, note, vel, slide ? 2 : 0, 0);
        else trig(ti, note, vel, slide, off, 0);
        for (int r = 1; r < ratch; r++)
            pend_add(E.frame + off + (uint64_t)(steplen * r / ratch), 1, ti, note, vel * 0.8f, 0, 0);
        if (!sample || t->p[P_MIDICH] > 0) {
            int gl = s->len < 1 ? 1 : s->len;
            Step *nx = &pp[(idx + gl) % len];
            double g = ((nx->flags & 3) == 3 && !sample) ? gl + 0.5 : gl - 0.4;
            pend_add(E.frame + off + (uint64_t)(steplen * g), 2, ti, 0, 0, 0, t->serial);
        }
    }
    if (ZS.an && LG.len[E.cur][1] > 0 && !(EX.maske & 128)) {                       /* die zweite Stimme: ihre eigene Linie, schweigt mit der Melodie */
        int len = LG.len[E.cur][1]; Step *s = &LG.s[E.cur][1][rel % len];
        int stumm = E.t[5].p[P_MUTE] > 0.5f || (brk >> 5 & 1) || (solo && !(solo >> 5 & 1)) || (zu_still >> 5 & 1)
                    || (zu_jetzt && ((ZU.stumm >> 5 & 1) || ((ZU.maske >> 5 & 1) && !(ZU.s[5][k - ZU.ab].flags & 4))));
        if ((s->flags & 1) && !stumm) {
            Trk *t = &E.t[ZW];
            zw_regler();
            trig(ZW, folge_ton(ZW, s->note), s->vel, (s->flags & 2) != 0, off, 0);
            if (t->p[P_TYPE] >= 0.5f) {
                int gl = s->len < 1 ? 1 : s->len;
                Step *nx = &LG.s[E.cur][1][(rel + gl) % len];
                double g = ((nx->flags & 3) == 3) ? gl + 0.5 : gl - 0.4;
                pend_add(E.frame + off + (uint64_t)(steplen * g), 2, ZW, 0, 0, 0, t->serial);
            }
        }
    }
    for (int i = 0; i < NX; i++) if (EX.maske >> i & 1) {       /* die Extra-Spuren: jede ihre eigene Linie, stumm mit ihrer Leitspur */
        int len = LG.len[E.cur][2 + i], l = EX.leit[i]; if (len <= 0) continue;
        Step *s = &LG.s[E.cur][2 + i][rel % len]; Trk *t = &E.t[XW + i];
        int stumm = t->p[P_MUTE] > 0.5f || E.t[l].p[P_MUTE] > 0.5f || (brk >> l & 1) || (solo && !(solo >> l & 1)) || (zu_still >> l & 1)
                    || (zu_jetzt && ((ZU.stumm >> l & 1) || (l != 3 && (ZU.maske >> l & 1) && !(ZU.s[l][k - ZU.ab].flags & 4))));
        if (!(s->flags & 1) || stumm) continue;
        if (s->prob < 100 && (frand() * 50 + 50) > s->prob) continue;
        if (s->vel < 110 && RANG16[(rel % len) & 15] >= (int)(rv_soll[l][RV_DICHTE] * 16.0f + 0.5f)) continue;
        int ratch = s->ratch < 1 ? 1 : s->ratch, note = folge_ton(XW + i, s->note);
        if (s->mt > 0) pend_add(E.frame + off + (uint64_t)(steplen * (s->mt > 90 ? 90 : s->mt) / 100.0), 1, XW + i, note, s->vel, 0, 0);
        else trig(XW + i, note, s->vel, (s->flags & 2) != 0, off, 0);
        for (int r = 1; r < ratch; r++) pend_add(E.frame + off + (uint64_t)(steplen * r / ratch), 1, XW + i, note, s->vel * 0.8f, 0, 0);
        if (t->p[P_TYPE] >= 0.5f) pend_add(E.frame + off + (uint64_t)(steplen * ((s->len < 1 ? 1 : s->len) - 0.4)), 2, XW + i, 0, 0, 0, t->serial);
    }
}

static struct { float x1, y1, x2, y2, lp[2], lp2[2], hp[2]; } BE = { 1, 0, 1, 0, {0, 0}, {0, 0}, {0, 0} };   /* Bandecho (siehe Delay) */

/* Mess-Zähler (ab 1.39, für werkzeug/abgleich.py): Energie je Spur hinter Pegel und Sidechain, vor den Bussen – wer trägt wie viel
   zur Mischung bei (Kick / Bass / Melodie / Rest). Ein Addieren je Spur und Block; tm_spur_energie liest und nullt. */
static double sp_energie[NT + 1], sp_aktiv[NT + 1];   /* (Platz NT: unbenutzt – die zweite Stimme zählt in zw_energie) */
void tm_spur_energie(double *o) { for (int i = 0; i < NT; i++) { o[i] = sp_energie[i]; sp_energie[i] = 0; } }
/* … und die Summe der vierten Potenzen: Σx⁴ / Σx² ist die Leistung der Spur, gewichtet mit ihrer Leistung – also wie laut sie ist,
   WENN sie spielt (Pausen und leise Ausklänge zählen kaum). Dieselbe Zahl steht je Klang in samples/merkmale.json („ew“). */
void tm_spur_aktiv(double *o) { for (int i = 0; i < NT; i++) { o[i] = sp_aktiv[i]; sp_aktiv[i] = 0; } }

/* ---- Effekte je Spur (ab 1.102, effekte.py) ----
   Die Regie gibt einer Spur oder einer Gruppe für ein paar Schritte einen Effekt – taktgenau, mit weichem Anfang und Ende:
     1 Hall · 2 Echo      der Anteil in den gemeinsamen Hall bzw. das Echo steigt
     3 Hochpass           fährt hinauf (die Spur wird dünn) und ist am Ende wieder offen
     4 Dumpf              das Filter fährt zu und wieder auf
     5 Stottern           das erste Stück (rate Schritte) wird wiederholt
     6 Rückwärts          jedes zweite Stück läuft rückwärts
     7 Gate               die Spur wird im Takt zerhackt
     8 Grob               weniger Stufen und Abtastwerte (Lo-Fi)
   Die Kick (Spur 0) bekommt nie einen. Extra-Spuren und zweite Stimme gehen mit ihrer Leitspur. Ein neuer Auftrag wartet in „vor“,
   bis sein Anfang kommt. Ohne Auftrag rechnet hier nichts, und der Ton bleibt Wert für Wert derselbe. */
#define FX_MAX 24000                                   /* längstes Stück fürs Stottern: eine halbe Sekunde bei 48 kHz */
typedef struct { int art, rate; int64_t ab; int dauer; float st; } FxA;
static FxA fx_jetzt[NT], fx_vor[NT];
static struct { float buf[FX_MAX], st1[4], halt; int n; double alt; } FXV[NV];
void tm_fx(int maske, int art, int ab, int dauer, float st, int rate) {
    if (art < 0 || art > 8 || !(st >= 0 && st <= 1.0f)) return;
    dauer = dauer < 1 ? 1 : dauer > 256 ? 256 : dauer; ab = ab < 0 ? 0 : ab > 256 ? 256 : ab; rate = rate < 1 ? 1 : rate > 8 ? 8 : rate;
    for (int t = 1; t < NT; t++) if (maske >> t & 1) { FxA a = { art, rate, naechster_takt() + ab, dauer, st }; fx_vor[t] = a; }
}
void tm_fx_aus(void) { memset(fx_jetzt, 0, sizeof(fx_jetzt)); memset(fx_vor, 0, sizeof(fx_vor)); }
/* verändert b (n Werte der Stimme ti) und den Hall-/Echo-Anteil; tr = Leitspur */
static void fx_spur(int ti, int tr, float *b, int n, float *ds, float *rs) {
    if (tr < 1 || tr >= NT || !E.playing) return;
    FxA *a = &fx_jetzt[tr]; double pos = E.pos;                     /* Stelle in Schritten am Anfang dieses Stücks */
    if (fx_vor[tr].art && pos >= (double)fx_vor[tr].ab - 1e-6) { *a = fx_vor[tr]; fx_vor[tr].art = 0; }
    if (!a->art) return;
    double x0 = pos - (double)a->ab;
    if (x0 >= a->dauer || x0 < -1.0) { a->art = 0; return; }
    float fl = 256.0f * (float)E.inc, st = a->st; if (fl > 0.4f) fl = 0.4f;    /* Blende: 256 Werte an beiden Enden */
    if (a->art <= 2) {                                              /* Hall, Echo: steigt über den ersten Schritt, fällt am Ende */
        float h = clampf((float)x0 + 0.3f, 0, 1) * clampf((float)(a->dauer - x0), 0, 1);
        if (a->art == 1) *rs = clampf(*rs + 0.75f * st * h, 0, 1); else *ds = clampf(*ds + 0.7f * st * h, 0, 1);
        return;
    }
    if (x0 < FXV[ti].alt || x0 - FXV[ti].alt > 4) { FXV[ti].n = 0; memset(FXV[ti].st1, 0, sizeof(FXV[ti].st1)); FXV[ti].halt = 0; }     /* neuer Auftrag */
    FXV[ti].alt = x0;
    int stueck = (int)(a->rate / E.inc); if (stueck > FX_MAX) stueck = FX_MAX; if (stueck < 64) stueck = 64;
    float stl = powf(2.0f, 12.0f - 7.0f * st); int halt = 1 + (int)(5 * st);
    for (int i = 0; i < n; i++) {
        double x = x0 + i * E.inc; if (x < 0) continue; if (x >= a->dauer) break;
        float in = b[i], y = in, w = clampf((float)x / fl, 0, 1) * clampf((float)(a->dauer - x) / fl, 0, 1);
        if (a->art == 3 || a->art == 4) {
            float lauf = (float)(x / a->dauer), h = lauf < 0.75f ? lauf / 0.75f : (1.0f - lauf) * 4.0f;     /* drei Viertel hin, ein Viertel zurück */
            float hz = a->art == 3 ? 60.0f * powf(2.0f, h * (3.0f + 2.2f * st)) : 12000.0f * powf(2.0f, -h * (2.5f + 2.5f * st));
            float c = 1.0f - expf(-2 * PI * hz / E.sr); float *s = FXV[ti].st1;
            s[0] += (in - s[0]) * c; s[1] += (s[0] - s[1]) * c;
            y = a->art == 4 ? s[1] : (in - s[0]); if (a->art == 3) { s[2] += (y - s[2]) * c; y -= s[2]; }
        } else if (a->art == 5 || a->art == 6) {
            int k = (int)(x / E.inc + 0.5), q = k / stueck, r = k % stueck; if (FXV[ti].n < stueck && q == 0) { FXV[ti].buf[r] = in; FXV[ti].n = r + 1; }
            else if (FXV[ti].n > 64) {
                int m = FXV[ti].n, rr = r < m ? r : m - 1; y = FXV[ti].buf[(a->art == 6 && (q & 1)) ? m - 1 - rr : rr];
                float e = r < 96 ? r / 96.0f : r > stueck - 97 ? (stueck - 1 - r) / 96.0f : 0.85f; y *= e < 0.85f ? e : 0.85f;                      /* Naht ohne Knacks */
            }
        } else if (a->art == 7) {
            float ph = (float)(x / a->rate - floor(x / a->rate)), g = ph < 0.5f ? clampf(ph * 40, 0, 1) : clampf(1 - (ph - 0.5f) * 25, 0, 1);
            y = in * (1.0f - st + st * g);
        } else { if (i % halt == 0) FXV[ti].halt = floorf(in * stl + 0.5f) / stl; y = FXV[ti].halt; float c = 0.35f; FXV[ti].st1[0] += (y - FXV[ti].st1[0]) * c; y = FXV[ti].st1[0]; }
        b[i] = in + (y - in) * w;
    }
}

/* ---- Ton für n Rahmen ab Versatz off ---- */
/* Pads: acht Knöpfe auf der Live-Seite spielen einzelne Klänge (Stimmen, Rufe, Effekte) – mit eigenen Stimmen neben den acht
   Spuren, auf die nächste Achtel gesetzt (läuft die Musik nicht: sofort). Echo und Hall bekommen sie mit.
   Stimm-Effekte (nur auf den Pads, tm_pad_fx): 1 Radio · 2 Rückwärts · 3 Tief · 4 Hoch · 5 Stotter · 6 Einfrieren · 7 Chor ·
   8 Wortsalat. Radio, Tief und Hoch wirken auch auf schon klingende Pads (man kann am Regler „fahren“), die anderen beim Anschlag. */
#define NPADV 8
#define NPADQ 8
enum { PFX_AUS, PFX_RADIO, PFX_RUECK, PFX_TIEF, PFX_HOCH, PFX_STOTTER, PFX_FREEZE, PFX_CHOR, PFX_SALAT, PFX_N };
typedef struct {
    double pos; float rate, gain, fade, ein; int on, slot, dir;
    int st_n; double st_t, st_len, st_anf;    /* Stotter: Wiederholungen übrig, Zeit im Stück, Stücklänge (Ausgaberahmen), Stückanfang */
    int chor;                                 /* 1 = eine Chor-Stimme (Terz/Quinte zu einer anderen) */
    int fr; double fr_t, fr_g0, fr_ph;         /* Einfrieren: 0 nein · 1 wartet · 2 steht; Wartezeit, Korn-Anfang, Phase */
    double sa_t, lauf;                        /* Wortsalat: Zeit bis zum nächsten Sprung · Laufzeit insgesamt */
    float radio, rg;                          /* Radio: Ausgleich für diesen Klang (tiefe Stimmen verlieren im Band mehr) · gleitender Wert */
} PVoice;
static PVoice padv[NPADV];
static struct { int slot, on; float rate, gain, radio; int64_t step; } padq[NPADQ];
static float pad_radio_naechst = 1.0f;                  /* Radio-Ausgleich für den nächsten Anschlag (tm_pad_radio vor tm_pad) */
static int pad_fx = 0; static float pad_fx_st = 0.5f, pad_tief_s = 1.0f; static Svf pad_rf[4];
static float pad_r_ein = 1e-6f, pad_r_g = 1.0f;                       /* Radio: Lautheit des Satzes (gleitend), Vorverstärkung der Zerre */
static double pad_stepl(void) { return E.inc > 1e-9 ? 1.0 / E.inc : E.sr * 0.125; }
static PVoice *pad_start(int slot, float rate, float gain, float radio);
static void pad_chor_dazu(PVoice *v);
/* Effekt wechseln: wirkt sofort – auch auf Sätze, die gerade laufen (vorher erst beim nächsten Anschlag) */
void tm_pad_fx(int art, float staerke) {
    if (art < 0 || art >= PFX_N) art = 0;
    int alt = pad_fx;
    pad_fx_st = clampf(staerke, 0, 1);
    if (art == alt) return;
    for (int i = 0; i < NPADV; i++) {                                    /* was der alte Effekt angerichtet hat, lösen */
        PVoice *v = &padv[i];
        if (!v->on) continue;
        if (alt == PFX_FREEZE) v->fr = 0;                                /* Einfrieren aus: was steht, läuft weiter */
        if (alt == PFX_STOTTER) v->st_n = 0;
        if (alt == PFX_SALAT) v->sa_t = 0;
        if (alt == PFX_RUECK && v->dir < 0) v->dir = 1;
        if (alt == PFX_CHOR && v->chor && v->fade <= 0) v->fade = 1.0f;
    }
    pad_fx = art;
    int n0 = NPADV;
    for (int i = 0; i < n0; i++) {                                       /* und den neuen gleich anwenden */
        PVoice *v = &padv[i];
        if (!v->on || v->fade > 0 || v->chor) continue;
        int len = E.slen[v->slot];
        if (art == PFX_RUECK) { v->dir = -1; if (v->pos > len - 2) v->pos = len - 2; }
        if (art == PFX_STOTTER) {                                        /* das gerade klingende Stück wiederholen */
            v->st_n = 2 + (int)(pad_fx_st * 6); v->st_len = pad_stepl() * (pad_fx_st > 0.75f ? 0.5 : 1.0); v->st_t = 0; v->st_anf = v->pos;
        }
        if (art == PFX_FREEZE) { v->fr = 1; v->fr_t = 1; }
        if (art == PFX_SALAT) v->sa_t = pad_stepl() * 0.5;
        if (art == PFX_CHOR) pad_chor_dazu(v);
    }
}
static PVoice *pad_start(int slot, float rate, float gain, float radio) {
    int w = 0; float leise = 1e9f;
    for (int i = 0; i < NPADV; i++) { if (!padv[i].on) { w = i; break; } if (padv[i].gain < leise) { leise = padv[i].gain; w = i; } }
    if (pad_fx != PFX_CHOR)
        for (int i = 0; i < NPADV; i++) if (padv[i].on && padv[i].slot == slot && padv[i].fade <= 0) padv[i].fade = 1.0f;
    if (pad_fx == PFX_FREEZE)                                           /* Einfrieren: ein neuer Anschlag löst das stehende Korn ab */
        for (int i = 0; i < NPADV; i++) if (padv[i].on && padv[i].fr == 2 && padv[i].fade <= 0) padv[i].fade = 1.0f;   /* derselbe Klang nochmal: der alte blendet aus */
    PVoice *v = &padv[w];
    memset(v, 0, sizeof(*v));
    v->on = 1; v->slot = slot; v->rate = rate; v->gain = gain; v->dir = 1; v->ein = 1.0f; v->radio = radio;
    v->rg = pad_fx == PFX_RADIO ? radio : 1.0f;
    int len = E.slen[slot];
    if (pad_fx == PFX_RUECK) { v->dir = -1; v->pos = len - 2; v->ein = 0; }
    if (pad_fx == PFX_STOTTER) {                                        /* 2–8 Wiederholungen eines Sechzehntels (stark: Zweiunddreißigstel) */
        v->st_n = 2 + (int)(pad_fx_st * 6); v->st_len = pad_stepl() * (pad_fx_st > 0.75f ? 0.5 : 1.0); v->st_anf = v->pos;
    }
    if (pad_fx == PFX_FREEZE) { v->fr = 1; v->fr_t = 0.25 * E.sr; }
    if (pad_fx == PFX_SALAT) v->sa_t = pad_stepl() * 2;
    return v;
}
/* Chor: zu einer laufenden Stimme Terz (aus der Tonleiter: klein oder groß) und Quinte dazu – an derselben Stelle im Satz */
static void pad_chor_dazu(PVoice *q) {
    int maske = (int)E.g[G_SCALE], terz = (maske > 0 && (maske >> 3 & 1)) ? 3 : 4;
    float mix = 0.35f + 0.55f * pad_fx_st;
    q->gain *= 0.8f; mix *= 0.8f;                                        /* der Chor wird voller, nicht lauter (−2 dB) */
    float r[3] = { exp2f(terz / 12.0f) * 1.003f, exp2f(7 / 12.0f) * 0.997f, 0.5f };
    int n = pad_fx_st > 0.6f ? 3 : 2;                                    /* stark: eine Oktave tiefer dazu */
    PVoice basis = *q;
    for (int k = 0; k < n; k++) {
        PVoice *v = pad_start(basis.slot, basis.rate * r[k], basis.gain * mix * (k == 2 ? 0.8f : 1.0f), basis.radio);
        if (v == q) continue;                                            /* alle Stimmen belegt und gerade diese verdrängt: lieber ohne */
        v->chor = 1; v->pos = basis.pos; v->dir = basis.dir; v->ein = basis.lauf > 0 ? 0 : 1.0f;
        v->st_n = 0; v->fr = 0; v->sa_t = 0;
    }
}
static void pad_ausloesen(int slot, float rate, float gain, float radio) {
    PVoice *v = pad_start(slot, rate, gain, radio);
    if (pad_fx == PFX_CHOR) pad_chor_dazu(v);
}
void tm_pad(int slot, float rate, float gain, int quant) {
    if (slot < 0 || slot >= NSAMP || !E.smp[slot] || E.slen[slot] < 2) return;
    rate = clampf(rate, 0.25f, 4.0f); gain = clampf(gain, 0, 4.0f);
    float radio = pad_radio_naechst; pad_radio_naechst = 1.0f;
    if (!quant || !E.playing) { pad_ausloesen(slot, rate, gain, radio); return; }
    int64_t s = E.next_step; if ((s - E.base) & 1) s++;
    for (int i = 0; i < NPADQ; i++) if (!padq[i].on) { padq[i].on = 1; padq[i].slot = slot; padq[i].rate = rate; padq[i].gain = gain; padq[i].radio = radio; padq[i].step = s; return; }
}
static float pad_ds = 0.3f, pad_rs = 0.25f;                 /* wie viel der Pads ins Echo und in den Hall geht */
void tm_pad_radio(float k) { pad_radio_naechst = clampf(k, 0.25f, 4.0f); }   /* vor tm_pad: so viel lauter/leiser in den Radio-Effekt */
void tm_pad_send(float echo, float hall) { pad_ds = clampf(echo, 0, 1.0f); pad_rs = clampf(hall, 0, 1.0f); }
void tm_pad_stop(void) { for (int i = 0; i < NPADV; i++) if (padv[i].on) padv[i].fade = 1.0f; for (int i = 0; i < NPADQ; i++) padq[i].on = 0; }
static void pad_faellig(int64_t schritt) {
    for (int i = 0; i < NPADQ; i++) if (padq[i].on && padq[i].step <= schritt) { padq[i].on = 0; pad_ausloesen(padq[i].slot, padq[i].rate, padq[i].gain, padq[i].radio); }
}
#define PAD_RADIO_LAUT 1.19f                                         /* das schmale Band so laut wie der Satz ohne Effekt (gemessen in LUFS) … */
#define PAD_RADIO_ST 0.41f                                           /* … stärker = schmaler und mehr Zerre, also mehr nachheben */
#define PAD_RADIO_ST2 0.74f
static inline float pad_weich(float x) { x = clampf(x, -3, 3); return x * (27 + x * x) / (27 + 9 * x * x); }   /* wie tanh */
static inline float pad_lesen(const float *d, int len, double p) {
    if (len < 2) return 0;                                              /* (ein Klang mit weniger als zwei Werten – oder gerade getauscht: nichts lesen; gefunden vom Kern-Zufallstest, 1.35) */
    if (!(p > 0)) p = 0;
    if (p > len - 2) p = len - 2;
    int ip = (int)p; float fr = (float)(p - ip);
    return d[ip] + (d[ip + 1] - d[ip]) * fr;
}
/* eine Pad-Stimme für n Rahmen in den Pad-Bus mischen */
static void pad_stimme(PVoice *s, float *bus, int n) {
    const float *d = E.smp[s->slot]; int len = E.slen[s->slot];
    if (!d) { s->on = 0; return; }
    float tief = pad_tief_s;
    double stl = pad_stepl();
    for (int i = 0; i < n; i++) {
        double r = s->rate * tief;
        float x;
        if (s->fr == 2) {                                               /* eingefroren: ein Korn schwebt, zwei Köpfe überblenden */
            double g = (0.04 + 0.21 * pad_fx_st) * E.sr * s->rate;
            s->fr_ph += r / g; s->fr_ph -= floor(s->fr_ph);
            double p2 = s->fr_ph + 0.5; if (p2 >= 1) p2 -= 1;
            float w1 = 0.5f - 0.5f * cosf(2 * PI * (float)s->fr_ph), w2 = 0.5f - 0.5f * cosf(2 * PI * (float)p2);
            x = (w1 * pad_lesen(d, len, s->fr_g0 + s->fr_ph * g) + w2 * pad_lesen(d, len, s->fr_g0 + p2 * g)) * 0.85f;
        } else {
            if (s->dir > 0 ? s->pos >= len - 2 : s->pos <= 0) { s->on = 0; break; }
            x = pad_lesen(d, len, s->pos);
            s->pos += r * s->dir;
            if (s->fr == 1 && (s->fr_t -= 1) <= 0) {                     /* einfrieren: die lauteste Stelle der nächsten 0,25 s – nie eine Pause */
                s->fr = 2; s->fr_ph = 0;
                int w = (int)(0.02 * E.sr), schritt = (int)(0.005 * E.sr); double beste = -1; s->fr_g0 = s->pos;
                for (int o = 0; o <= (int)(0.25 * E.sr); o += schritt) {
                    int a0 = (int)s->pos + (s->dir > 0 ? o : -o - w);
                    if (a0 < 0 || a0 + w >= len - 2) break;
                    double e = 0; for (int k = 0; k < w; k += 4) e += fabsf(d[a0 + k]);
                    if (e > beste) { beste = e; s->fr_g0 = a0; }
                }
            }
            if (s->st_n > 0 && (s->st_t += 1) >= s->st_len) {            /* Stotter: zurück an den Anfang des Stücks */
                s->st_t = 0; s->st_n--; s->pos = s->st_anf; s->ein = 0;
            }
            if (s->sa_t > 0 && (s->sa_t -= 1) <= 0) {                     /* Wortsalat: auf die nächste Achtel woanders hinspringen */
                s->sa_t = stl * 2;
                if (frand() * 0.5f + 0.5f < 0.35f + 0.65f * pad_fx_st) { s->pos = (frand() * 0.5 + 0.5) * (len - 2) * 0.9; s->ein = 0; }
                if (s->lauf > len / s->rate * 1.2) s->fade = s->fade > 0 ? s->fade : 1.0f;
            }
        }
        if (s->ein < 1.0f) { s->ein += 1.0f / (0.004f * E.sr); if (s->ein > 1.0f) s->ein = 1.0f; x *= s->ein; }
        s->rg += ((pad_fx == PFX_RADIO ? s->radio : 1.0f) - s->rg) * 0.002f;
        x *= s->gain * s->rg;
        if (s->fade > 0) { x *= s->fade; s->fade -= 1.0f / (0.03f * E.sr); if (s->fade <= 0) { s->on = 0; break; } }
        bus[i] += x;
        s->lauf += 1;
    }
}

/* Lebendigkeit: jede Spur atmet langsam über 16–32 Takte – Filter der Synths, Echo- und Hall-Anteil, Stereo-Lage der Becken und
   der Percussion. Die Phase hängt an der Liedposition (Takte), nicht an der Uhr: dieselbe Stelle klingt beim Wiederholen gleich. */
static const float LEB_TAKTE[NT] = { 32, 24, 20, 28, 32, 16, 24, 28 };
static float leben_welle(int ti, int art) {
    if (!E.playing) return 0.0f;
    float takte = (float)(E.pos / 16.0);
    float per = LEB_TAKTE[ti] * (1.0f + 0.37f * (float)art);
    return sinf(2 * PI * takte / per + 1.7f * (float)ti + 2.3f * (float)art);
}

/* ---- Stimme stimmen („Autotune“): Tonhöhe des Eingangs erkennen und sanft auf den nächsten Ton der Tonleiter schieben ----
   Erkennen: YIN auf einer auf 12 kHz verkleinerten Kopie, alle 256 Abtastwerte, 80–900 Hz.
   Schieben: zwei Lese-Köpfe in einer Verzögerung, die gegeneinander überblenden (Fenster 1536 Werte ≈ 32 ms, im Mittel gut 16 ms
   Versatz). Für leichtes Korrigieren (bis gut einen Halbton) klingt das natürlich; ganz zurückgedreht (0) läuft der Eingang unberührt. */
#define AT_N 4096
#define AT_D 1024
#define AT_FEN 1536.0f
static struct {
    float buf[AT_N]; int w;                                     /* Eingang, volle Abtastrate */
    float dec[AT_D]; int dw, dz; float lp, acc; int an;         /* 12-kHz-Kopie fürs Erkennen */
    float ph, halbton, ziel, sicher; int seit;                  /* Lese-Phase, aktuelle Verschiebung (Halbtöne), Ziel */
} AT;
static float at_ton(float midi) {                               /* nächster Ton der Tonleiter (MIDI-Zahl, ganzzahlig) */
    int maske = (int)E.g[G_SCALE], wurzel = (int)E.g[G_ROOT];
    int n0 = (int)floorf(midi + 0.5f); float best = (float)n0, bd = 99;
    for (int k = -2; k <= 2; k++) {
        int n = n0 + k, st = ((n - wurzel) % 12 + 12) % 12;
        if (maske > 0 && !(maske >> st & 1)) continue;
        float d = fabsf((float)n - midi); if (d < bd) { bd = d; best = (float)n; }
    }
    return best;
}
static void at_erkennen(void) {
    enum { W = 400, TMIN = 13, TMAX = 150 };
    static float x[W + TMAX + 2], d[TMAX + 2];
    int start = AT.dw - (W + TMAX + 1);
    float en = 0;
    for (int i = 0; i < W + TMAX + 1; i++) { x[i] = AT.dec[(start + i + AT_D * 4) % AT_D]; en += x[i] * x[i]; }
    if (en < 1e-5f * (W + TMAX)) { AT.sicher = 0; return; }       /* still: nichts zu erkennen */
    float summe = 0; int tau = -1;
    d[0] = 1;
    for (int t = 1; t <= TMAX; t++) {
        float s = 0;
        for (int j = 0; j < W; j++) { float q = x[j] - x[j + t]; s += q * q; }
        summe += s; d[t] = s * t / (summe + 1e-12f);
        if (t > TMIN + 1 && tau < 0 && d[t - 1] < 0.18f && d[t - 1] <= d[t] && d[t - 1] <= d[t - 2]) tau = t - 1;
    }
    if (tau < 0) { AT.sicher = 0; return; }
    float a = d[tau - 1], b = d[tau], c = d[tau + 1], den = a - 2 * b + c;
    float tf = tau + (fabsf(den) > 1e-9f ? 0.5f * (a - c) / den : 0);
    float f0 = (E.sr / 4.0f) / tf;
    if (f0 < 75 || f0 > 950) { AT.sicher = 0; return; }
    float midi = 69 + 12 * log2f(f0 / 440.0f);
    AT.sicher = 1 - b;
    AT.ziel = at_ton(midi) - midi;
}
static inline float at_lesen(float verz) {
    float rp = AT.w - verz; while (rp < 0) rp += AT_N;
    int i0 = (int)rp; float fr = rp - i0;
    return AT.buf[i0 & (AT_N - 1)] * (1 - fr) + AT.buf[(i0 + 1) & (AT_N - 1)] * fr;
}
static float at_schritt(float x, float staerke) {
    AT.buf[AT.w] = x; AT.w = (AT.w + 1) & (AT_N - 1);
    AT.lp += 0.45f * (x - AT.lp); AT.acc += AT.lp;              /* einfach geglättet und je vier zu einem zusammengefasst */
    if (++AT.an == 4) { AT.dec[AT.dw] = AT.acc * 0.25f; AT.dw = (AT.dw + 1) % AT_D; AT.acc = 0; AT.an = 0; }   /* (Zähler bleibt im Ring: lief sonst nach gut zwei Tagen über – dann ein Schreiben vor den Puffer) */
    if (++AT.seit >= 256) {
        AT.seit = 0;
        at_erkennen();
        float soll = AT.sicher > 0.6f ? AT.ziel * staerke : 0;  /* ohne klaren Ton: langsam zurück auf „unverändert“ */
        float k = AT.sicher > 0.6f ? 0.12f + 0.5f * staerke : 0.05f;
        AT.halbton += (soll - AT.halbton) * k;
    }
    float r = exp2f(AT.halbton / 12.0f);
    AT.ph += (1.0f - r) / AT_FEN; AT.ph -= floorf(AT.ph);
    float p2 = AT.ph + 0.5f; if (p2 >= 1) p2 -= 1;
    float g1 = 0.5f - 0.5f * cosf(2 * PI * AT.ph), g2 = 0.5f - 0.5f * cosf(2 * PI * p2);
    return g1 * at_lesen(48 + AT.ph * AT_FEN) + g2 * at_lesen(48 + p2 * AT_FEN);
}
float tm_in_tune_halbton(void) { return AT.halbton; }

/* ===================== Mastering: die Summe klingt wie fertig produziert =====================
   Vor der Summe: Bus-Gruppen (Drums 0–3, Bass 4, Musik 5–6, FX 7 + Pads) – der Bass unter 120 Hz mono, Bass und Musik
   weichen der Kick ein wenig aus (Ducking, je Stil 0 … 6 dB).  Auf der Summe, in dieser Reihenfolge:
     Lautheits-Regelung (langsam, misst Lautheit nach EBU R128 mit K-Gewichtung) → EQ (Hochpass 27 Hz, Low-Shelf, Kerbe bei 300 Hz
     gegen Matsch, Luft) → Kleber (RMS-Bus-Kompressor 2 : 1) → drei Bänder (Linkwitz-Riley 4. Ordnung bei 180 Hz und 3 kHz) mit
     eigener Dynamik und Bass-Obertönen → Band/Röhre (2-fach überabgetastet; bei Last als Polynom ohne Überabtastung)
     → Stereo-Breite (M/S, Breite nur über 200 Hz, unter 120 Hz mono) → Begrenzer mit 1,5 ms Vorschau, Decke −1 dBTP
     (True-Peak: Zwischenwerte vierfach überabgetastet, Polyphasen-FIR mit 16 Abgriffen je Phase).
   Alles echtzeitfest: kein Speicher im Rückruf, keine Sperren, Regelwerte nur alle 16 Werte neu, winzige Zahlen werden genullt.
   Ein- und Ausschalten blendet über (80 ms); die Laufzeit (≈ 2 ms) bleibt dabei immer gleich – kein Sprung, kein Knacks.
   Der Begrenzer sitzt hinter dem Überblenden: auch ausgeschaltet und beim Umschalten bleibt alles unter −1 dBTP (Decke −1,4).
   Profil-Werte gleiten (rund 3 s): ein Stilwechsel morpht den Klang, er springt nie. */
#define SHELL_GRUND 0.4f               /* Grundwert der Synth-Helligkeit */
enum { MA_AN, MA_ZIEL, MA_WAERME, MA_BREITE, MA_TIEF, MA_MITTE, MA_LUFT, MA_KLEBER, MA_MEHRBAND, MA_SAETT, MA_OBERTON,
       MA_DUCK, MA_MONO, MA_PBREITE, MA_STUFE,
       /* ab 1.39 – Feinschliff (gehören zur Mischung, wirken auch bei ausgeschaltetem Mastering):
          Raum: Anteil des Hall-Rückwegs (1 = wie gemischt), Vorverzögerung (ms), Hochpass (Hz), Ducking durch die Kick (0 … 1)
          Breite je Rolle: Hats/Percussion, Fläche/Akkorde (die Melodie ein Drittel davon), Effekte – als dekorrelierte Seite (mono-fest)
          Leben in den Drums: Stärke (0 … 1, 0,5 = Grundwert), größter Timing-Verzug (ms), Saat des Tracks (fester Zufall) */
       MA_RAUM, MA_RVOR, MA_RHP, MA_RDUCK, MA_BR_DRUMS, MA_BR_MUSIK, MA_BR_FX, MA_DLEBEN, MA_DZEIT, MA_SAAT,
       /* ab 1.46 – Synth-Helligkeit: 0 dunkler … 1 heller, Grundwert 0,4 (versetzt Filter und Höhen-Abfall aller Synth-Stimmen) */
       MA_SHELL, MA_N };
typedef struct { float b0, b1, b2, a1, a2; } Bq;
typedef struct { float z1, z2; } BqZ;
static inline float bq(const Bq *c, BqZ *s, float x) {
    float y = c->b0 * x + s->z1;
    s->z1 = c->b1 * x - c->a1 * y + s->z2; s->z2 = c->b2 * x - c->a2 * y;
    return y;
}
static inline void bq_null(BqZ *s) { if (fabsf(s->z1) < 1e-15f) s->z1 = 0; if (fabsf(s->z2) < 1e-15f) s->z2 = 0; }
/* Entwürfe nach dem RBJ-Kochbuch (art: 0 Tiefpass, 1 Hochpass, 2 Glocke, 3 Low-Shelf, 4 High-Shelf, 5 Allpass) */
static Bq bq_entwurf(int art, float f, float q, float db, float sr) {
    float w = 2 * PI * clampf(f, 5.0f, 0.45f * sr) / sr, cw = cosf(w), sw = sinf(w), al = sw / (2 * q), A = exp2f(db / 40.0f * 3.3219281f);
    float b0 = 1, b1 = 0, b2 = 0, a0 = 1, a1 = 0, a2 = 0;
    if (art == 0) { b0 = (1 - cw) / 2; b1 = 1 - cw; b2 = b0; a0 = 1 + al; a1 = -2 * cw; a2 = 1 - al; }
    else if (art == 1) { b0 = (1 + cw) / 2; b1 = -(1 + cw); b2 = b0; a0 = 1 + al; a1 = -2 * cw; a2 = 1 - al; }
    else if (art == 2) { b0 = 1 + al * A; b1 = -2 * cw; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * cw; a2 = 1 - al / A; }
    else if (art == 3 || art == 4) {
        float sa = 2 * sqrtf(A) * al, s = art == 3 ? -1.0f : 1.0f;
        b0 = A * ((A + 1) + s * (A - 1) * cw + sa); b1 = -2 * s * A * ((A - 1) + s * (A + 1) * cw); b2 = A * ((A + 1) + s * (A - 1) * cw - sa);
        a0 = (A + 1) - s * (A - 1) * cw + sa; a1 = 2 * s * ((A - 1) - s * (A + 1) * cw); a2 = (A + 1) - s * (A - 1) * cw - sa;
    } else { b0 = 1 - al; b1 = -2 * cw; b2 = 1 + al; a0 = 1 + al; a1 = -2 * cw; a2 = 1 - al; }
    Bq c = { b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0 };
    return c;
}
static inline float db_zu(float db) { return exp2f(db * 0.16609640f); }     /* 10^(dB/20) ohne powf */
static inline float zu_db(float x) { return 20.0f * lg10(x + 1e-12f); }

#define MS_OS 16                                     /* Halbband-Filter fürs Überabtasten: 16 Abgriffe je Zweig (31 lang) */
#define MS_OSD 15                                    /* Laufzeit des Überabtastens in Werten der normalen Rate */
#define MS_LMAX 256                                  /* größte Vorschau des Begrenzers */
#define MS_VMAX 512                                  /* Verzögerung für den unbearbeiteten Weg */
#define MS_TPN 16                                    /* Zwischenwert-Schätzung: 16 Abgriffe je Phase (Polyphasen-FIR, 4-fach) */
#define MS_KT 16                                     /* Regelwerte alle 16 Werte */
#define MS_G_RUHIG 1.5f                              /* so wenig darf die Verstärkung über 3 s gewandert sein, damit die Nachregelung rechnet (ab 1.49) */
static struct {
    float ziel[MA_N], ist[MA_N]; int aktiv; float mix, stufe;
    /* Busse */
    float kick[CH], kenv, kref; BqZ bmono[2]; Bq lr120h;
    float kduck[CH]; Bq rhp; BqZ rhpz; float rhp_stand; float br[NT]; double hall_e;   /* Raum und Breite (ab 1.39) */
    /* Lautheit (K-Gewichtung, 100-ms-Blöcke) */
    Bq k1, k2; BqZ kein[2][2], kaus[2][2]; double e_ein, e_aus; int bn, blen;
    float bl_aus[30], bl_ein[4]; int bi, bv, bj; float lufs_st, lufs_mom, lein_lang; int lein_da; float korr, g_db, g_lin, g_schritt, schnell;
    float g_hist[30];                                 /* die Verstärkung der letzten 30 Blöcke (3 s) – so weit zurück wie lufs_st reicht (ab 1.49) */
    /* EQ */
    Bq hp, ls, gl, hs; BqZ eq[2][4]; float eq_stand[3];
    /* Kleber */
    float kl_det, kl_gr; float kl_g, kl_gs;
    /* drei Bänder */
    Bq x1t, x1h, x2t, x2h, ap2; BqZ xz[2][9]; float bdet[3], bmit[3], bgr[3], bg[3], bgs[3]; Bq ob_hp; BqZ obz[2]; float ob_env, ob_k;
    /* Sättigung */
    float hb[MS_OS]; float osx[2][MS_OS], ose[2][MS_OS], oso[2][MS_OS]; int osi; float dcx[2], dcy[2];
    float s_d, s_b, s_n, s_a;
    /* Breite */
    Bq w200; BqZ wz[5]; Bq w120; float breite; float wm, ws, wg;      /* wm, ws, wg: Mono-Wächter (ab 1.39) */
    /* Begrenzer */
    float tp[3][MS_TPN]; float tp_summe; Bq nyq; BqZ nyqz[2]; float lx[2][MS_TPN]; int L; float ldl[2][MS_LMAX + 8]; int lw; float hq_v[MS_LMAX + 2]; long long hq_i[MS_LMAX + 2]; int hq_a, hq_e; long long lpos;
    float box[MS_LMAX]; double box_s; int box_i; float lenv, lrel, decke, l_gr_max, spitze;
    /* unbearbeiteter Weg (gleich lang verzögert) */
    float vd[2][MS_VMAX]; int vw, vlat;
    int kt; float sr;
} MS;

static void ms_leeren(void);
static void ms_rollen(void);
/* Breite je Spur aus den Rollen-Werten: Kick und Bass nie, Snare kaum, Hats und Percussion, Melodie wenig, Fläche/Akkorde, Effekte.
   Der Regler „Breite“ (0 … 1, 0,5 = Grundwert) dreht alles gemeinsam von aus bis doppelt. */
static void ms_rollen(void) {
    float b = 2.0f * MS.ist[MA_BREITE], d = MS.ist[MA_BR_DRUMS] * b, m = MS.ist[MA_BR_MUSIK] * b, f = MS.ist[MA_BR_FX] * b;
    MS.br[0] = 0; MS.br[1] = 0.25f * d; MS.br[2] = d; MS.br[3] = d; MS.br[4] = 0; MS.br[5] = 0.33f * m; MS.br[6] = m; MS.br[7] = f;
    for (int i = 0; i < NT; i++) MS.br[i] = clampf(MS.br[i], 0, 0.9f);
}
static void ms_init(double sr) {
    float s = (float)sr;
    memset(&MS, 0, sizeof(MS));
    MS.sr = s;
    float std[MA_N] = { 0, -12, 0.5f, 0.5f, 1.5f, -1.5f, 1.5f, 0.5f, 0.5f, 0.35f, 0.4f, 2.0f, 1.0f, 1.1f, 1,
                        1.0f, 12.0f, 180.0f, 0.3f, 0.3f, 0.45f, 0.5f, 0.5f, 2.0f, 1.0f, SHELL_GRUND };
    memcpy(MS.ziel, std, sizeof(std)); memcpy(MS.ist, std, sizeof(std));
    MS.stufe = 1; MS.lufs_st = MS.lufs_mom = -70; MS.g_lin = 1; MS.kref = 0.05f; MS.ob_env = 0.01f; MS.rhp_stand = -1;
    ms_rollen();
    /* K-Gewichtung (ITU-R BS.1770) für jede Abtastrate */
    { float K = tanf(PI * 1681.9744510f / s), Vh = db_zu(3.99984385f), Vb = powf(Vh, 0.49966677f), Q = 0.70717524f, a0 = 1 + K / Q + K * K;
      MS.k1.b0 = (Vh + Vb * K / Q + K * K) / a0; MS.k1.b1 = 2 * (K * K - Vh) / a0; MS.k1.b2 = (Vh - Vb * K / Q + K * K) / a0;
      MS.k1.a1 = 2 * (K * K - 1) / a0; MS.k1.a2 = (1 - K / Q + K * K) / a0; }
    { float K = tanf(PI * 38.135470876f / s), Q = 0.50032704f, a0 = 1 + K / Q + K * K;
      MS.k2.b0 = 1; MS.k2.b1 = -2; MS.k2.b2 = 1; MS.k2.a1 = 2 * (K * K - 1) / a0; MS.k2.a2 = (1 - K / Q + K * K) / a0; }
    MS.blen = (int)(s * 0.1f);
    /* Weichen und feste Filter */
    MS.lr120h = bq_entwurf(1, 120, 0.70710678f, 0, s);
    MS.x1t = bq_entwurf(0, 180, 0.70710678f, 0, s); MS.x1h = bq_entwurf(1, 180, 0.70710678f, 0, s);
    MS.x2t = bq_entwurf(0, 3000, 0.70710678f, 0, s); MS.x2h = bq_entwurf(1, 3000, 0.70710678f, 0, s);
    MS.ap2 = bq_entwurf(5, 3000, 0.70710678f, 0, s);
    MS.ob_hp = bq_entwurf(1, 110, 0.70710678f, 0, s);
    MS.w200 = bq_entwurf(1, 200, 0.70710678f, 0, s);
    MS.w120 = bq_entwurf(1, 150, 0.70710678f, 0, s);         /* Summe: Seite erst ab 150 Hz, 48 dB je Oktave (bei 120 Hz −21 dB, bei 100 Hz −31 dB) */
    MS.hp = bq_entwurf(1, 27, 0.70710678f, 0, s);
    MS.eq_stand[0] = MS.eq_stand[1] = MS.eq_stand[2] = 99;   /* EQ beim ersten Regeltakt entwerfen */
    /* Halbband-Filter (31 Abgriffe, Blackman): ungerade Abgriffe, Summe 0,5 – der mittlere ist 0,5 */
    { float sum = 0;
      for (int i = 0; i < MS_OS; i++) { int k = 2 * i - 15; float x = (float)k, w = 0.42f + 0.5f * cosf(PI * x / 16.0f) + 0.08f * cosf(2 * PI * x / 16.0f);
        MS.hb[i] = sinf(PI * x / 2) / (PI * x) * w; sum += MS.hb[i]; }
      for (int i = 0; i < MS_OS; i++) MS.hb[i] *= 0.5f / sum; }
    /* echte True-Peak-Erkennung: vierfach überabgetastet mit einem Polyphasen-FIR (je Phase 16 Abgriffe, gefenstertes sinc,
       Blackman über ±8,5 Werte) – die drei Zwischenwerte zwischen x[7] und x[8]. tp_summe = Σ|h| der ungünstigsten Phase:
       liegt das Fenster darunter sicher unter der Decke, braucht es die Zwischenwerte gar nicht (spart Rechenzeit). */
    MS.tp_summe = 1.0f;
    MS.nyq = bq_entwurf(0, 19000, 0.70710678f, 0, s);      /* vor dem Begrenzer: nichts dicht an der Nyquist-Grenze – dort wären die Zwischenwerte am größten und am schwersten zu schätzen */
    for (int p = 0; p < 3; p++) {
        float fr = 0.25f * (p + 1), sum = 0, betrag = 0;
        for (int j = 0; j < MS_TPN; j++) { float t = fr - (float)(j - 7), u = t / 8.5f;
            float w = 0.42f + 0.5f * cosf(PI * u) + 0.08f * cosf(2 * PI * u);
            MS.tp[p][j] = (fabsf(t) < 1e-6f ? 1.0f : sinf(PI * t) / (PI * t)) * w; sum += MS.tp[p][j]; }
        for (int j = 0; j < MS_TPN; j++) { MS.tp[p][j] /= sum; betrag += fabsf(MS.tp[p][j]); }
        if (betrag > MS.tp_summe) MS.tp_summe = betrag;
    }
    MS.L = (int)(s * 0.0015f + 0.5f); if (MS.L < 8) MS.L = 8; if (MS.L > MS_LMAX) MS.L = MS_LMAX;
    MS.lrel = 1.0f - expf(-1.0f / (s * 0.08f)); MS.lenv = 1; MS.decke = 0.845f;          /* −1,46 dBTP: gut 0,4 dB Reserve unter −1 dBTP (Messfilter, MP3, Wandler; ab 1.39 eine Spur mehr –
                                                                                             die helleren Mischungen haben mehr Anteile dicht an der Nyquist-Grenze, dort schätzt der Begrenzer knapper) */
    for (int i = 0; i < MS.L; i++) MS.box[i] = 1.0f;
    MS.box_s = MS.L;
    MS.vlat = MS_OSD;                                         /* der unbearbeitete Weg wartet auf die Sättigung, dann gemeinsam in den Begrenzer */
    ms_leeren();
}
/* Zustand aller Filter löschen (nach einem kaputten Wert oder vor dem Wiederanlauf) – Einstellungen bleiben */
static void ms_leeren(void) {
    /* was über die Zeit gemessen und geregelt wird, bleibt – außer es ist kaputt */
    if (!(MS.g_db > -40.0f && MS.g_db < 40.0f) || !(MS.g_lin > 0.0f && MS.g_lin < 100.0f)) { MS.g_db = 0; MS.g_lin = 1; MS.g_schritt = 0; }
    if (!(MS.korr > -10.0f && MS.korr < 10.0f)) MS.korr = 0;
    if (!(MS.lein_lang > -100.0f && MS.lein_lang < 30.0f)) { MS.lein_da = 0; MS.lein_lang = -30; }
    if (!(MS.kref > 0.0f && MS.kref < 10.0f)) MS.kref = 0.05f;
    if (!(MS.ob_env > 0.0f && MS.ob_env < 10.0f)) MS.ob_env = 0.01f;
    if (!(MS.e_ein >= 0 && MS.e_ein < 1e12) || !(MS.e_aus >= 0 && MS.e_aus < 1e12)) { MS.e_ein = MS.e_aus = 0; MS.bn = 0; }
    for (int i = 0; i < 30; i++) if (!(MS.bl_aus[i] >= 0 && MS.bl_aus[i] < 1e6f)) MS.bl_aus[i] = 0;
    for (int i = 0; i < 4; i++) if (!(MS.bl_ein[i] >= 0 && MS.bl_ein[i] < 1e6f)) MS.bl_ein[i] = 0;
    for (int i = 0; i < 30; i++) if (!(MS.g_hist[i] > -40.0f && MS.g_hist[i] < 40.0f)) MS.g_hist[i] = MS.g_db;
    for (int i = 0; i < MA_N; i++) if (!(MS.ist[i] > -1e6f && MS.ist[i] < 1e6f)) MS.ist[i] = MS.ziel[i];
    MS.l_gr_max = 0; MS.spitze = 0; MS.eq_stand[0] = MS.eq_stand[1] = MS.eq_stand[2] = 99;
    memset(MS.bmono, 0, sizeof(MS.bmono)); memset(MS.kein, 0, sizeof(MS.kein)); memset(MS.kaus, 0, sizeof(MS.kaus));
    memset(MS.eq, 0, sizeof(MS.eq)); memset(MS.xz, 0, sizeof(MS.xz)); memset(MS.obz, 0, sizeof(MS.obz)); memset(MS.wz, 0, sizeof(MS.wz));
    memset(MS.osx, 0, sizeof(MS.osx)); memset(MS.ose, 0, sizeof(MS.ose)); memset(MS.oso, 0, sizeof(MS.oso));
    memset(MS.dcx, 0, sizeof(MS.dcx)); memset(MS.dcy, 0, sizeof(MS.dcy)); memset(MS.lx, 0, sizeof(MS.lx)); memset(MS.ldl, 0, sizeof(MS.ldl));
    memset(MS.vd, 0, sizeof(MS.vd)); memset(MS.nyqz, 0, sizeof(MS.nyqz)); MS.kl_det = MS.kl_gr = 0; MS.kenv = 0;
    memset(&MS.rhpz, 0, sizeof(MS.rhpz)); memset(MS.kduck, 0, sizeof(MS.kduck));
    for (int b = 0; b < 3; b++) { MS.bdet[b] = 0; MS.bgr[b] = 0; MS.bg[b] = 1; MS.bgs[b] = 0; MS.bmit[b] = -40; }
    MS.hq_a = MS.hq_e = 0; MS.lpos = 0; for (int i = 0; i < MS.L; i++) MS.box[i] = 1.0f;
    MS.box_s = MS.L; MS.box_i = 0; MS.lenv = 1; MS.kl_g = 1; MS.kl_gs = 0; MS.wm = MS.ws = 0; MS.wg = 1;
}
void tm_master(int id, float v) {
    if (id < 0 || id >= MA_N || !(v > -1e6f && v < 1e6f)) return;
    static const float LO[MA_N] = { 0, -24, 0, 0, -3, -6, -3, 0, 0, 0, 0, 0, 0, 0.5f, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    static const float HI[MA_N] = { 1, -6, 1, 1, 6, 0, 6, 1, 1, 1, 1, 8, 1, 1.6f, 1, 2, 120, 600, 1, 0.9f, 0.9f, 0.9f, 1, 12, 16777215.0f, 1 };
    v = clampf(v, LO[id], HI[id]);
    if (id == MA_SAAT) { MS.ziel[id] = MS.ist[id] = floorf(v); return; }   /* die Saat gleitet nicht */
    if (!MS.aktiv && id != MA_AN && id != MA_STUFE) MS.ist[id] = v;        /* vor dem ersten Einschalten: gleich am Ziel (kein Morphen vom Grundwert) */
    if (id == MA_AN) { v = v > 0.5f ? 1.0f : 0.0f; MS.aktiv = 1; }
    if (id == MA_STUFE) v = v > 0.5f ? 1.0f : 0.0f;                     /* 1 = voll (überabgetastet, drei Bänder), 0 = einfach */
    MS.ziel[id] = v;
}
float tm_master_get(int id) { return (id >= 0 && id < MA_N) ? MS.ist[id] : 0; }
static uint32_t dl_saat(void) { return (uint32_t)MS.ist[MA_SAAT]; }
static float dl_staerke(void) { return 2.0f * MS.ist[MA_DLEBEN]; }                       /* 0 … 2, Grundwert 1 */
static float dl_verzug(void) { return 2.0f * MS.ist[MA_DLEBEN] * MS.ist[MA_DZEIT] * 0.001f * MS.sr; }
double tm_hall_energie(void) { double e = MS.hall_e; MS.hall_e = 0; return e; }           /* Mess-Zähler: Energie des Hall-Rückwegs */
/* Hochpass vor dem Hall neu entwerfen, wenn sich die Frequenz geändert hat (je Block, nicht je Wert) */
static void ms_raum_block(void) {
    float f = MS.ist[MA_RHP];
    if (fabsf(f - MS.rhp_stand) > 0.5f) { MS.rhp = bq_entwurf(1, f < 20.0f ? 20.0f : f, 0.70710678f, 0, MS.sr); MS.rhp_stand = f; }
    bq_null(&MS.rhpz);
}

/* Bus-Stufe: Bass und Musik nach den Spuren – Kick-Ducking, Bass unter 120 Hz mono. m = wie viel Mastering (0 … 1). */
static void ms_busse(int n, float *bassL, float *bassR, float *musL, float *musR, float *oL, float *oR) {
    float m = MS.mix;
    float bpm = E.g[G_BPM] > 40 ? E.g[G_BPM] : 120, rel = expf(-1.0f / (MS.sr * 0.3f * 60.0f / bpm));
    float att = 1.0f - expf(-1.0f / (MS.sr * 0.0015f));
    for (int i = 0; i < n; i++) {                              /* Hüllkurve der Kick (0 … 1): für Bass, Musik und den Hall-Rückweg */
        float a = MS.kick[i] < 4.0f ? MS.kick[i] : 4.0f;
        if (a > MS.kenv) MS.kenv += (a - MS.kenv) * att; else MS.kenv *= rel;
        if (MS.kenv > MS.kref) MS.kref = MS.kenv; else MS.kref *= 0.99998f;
        float e = MS.kenv / (MS.kref + 1e-4f); MS.kduck[i] = e > 1 ? 1 : e;
    }
    if (MS.kref < 0.02f) MS.kref = 0.02f;
    if (MS.kenv < 1e-12f) MS.kenv = 0;
    if (m <= 0.0f) {
        for (int i = 0; i < n; i++) { oL[i] += bassL[i] + musL[i]; oR[i] += bassR[i] + musR[i]; }
        return;
    }
    float tief = (1.0f - db_zu(-MS.ist[MA_DUCK])) * m, mono = MS.ist[MA_MONO] * m;   /* der Bass weicht ganz aus, die Musik nur zu 40 % */
    for (int i = 0; i < n; i++) {
        float e = MS.kduck[i];
        float g = 1.0f - tief * e, gm = 1.0f - 0.4f * tief * e;
        float l = bassL[i], r = bassR[i], si = 0.5f * (l - r);
        float hs = bq(&MS.lr120h, &MS.bmono[1], bq(&MS.lr120h, &MS.bmono[0], si));     /* Seite ohne Tiefen (Linkwitz-Riley) */
        si += mono * (hs - si);
        float mi = 0.5f * (l + r);
        oL[i] += (mi + si) * g + musL[i] * gm; oR[i] += (mi - si) * g + musR[i] * gm;
    }
    bq_null(&MS.bmono[0]); bq_null(&MS.bmono[1]);
}

/* Regeltakt: Profil-Werte gleiten, Filter neu entwerfen, Kompressoren und Bänder rechnen */
static void ms_regeln(void) {
    float k = 1.0f - expf(-(float)MS_KT / (MS.sr * 1.2f));                  /* Profil gleitet mit rund 1,2 s (≈ 3–4 s bis fast ganz) */
    for (int i = 0; i < MA_N; i++) {
        if (i == MA_AN || i == MA_STUFE || i == MA_SAAT) continue;
        float d = MS.ziel[i] - MS.ist[i];
        MS.ist[i] = fabsf(d) < 1e-4f ? MS.ziel[i] : MS.ist[i] + d * k;
    }
    { float d = MS.ziel[MA_STUFE] - MS.stufe, mx = (float)MS_KT / (0.03f * MS.sr); MS.stufe += clampf(d, -mx, mx); }
    float w = MS.ist[MA_WAERME] - 0.5f;
    float tief = MS.ist[MA_TIEF] + 2.0f * w, mitte = MS.ist[MA_MITTE], luft = MS.ist[MA_LUFT] - 1.5f * w;
    if (fabsf(tief - MS.eq_stand[0]) > 0.01f) { MS.ls = bq_entwurf(3, 90, 0.7f, tief, MS.sr); MS.eq_stand[0] = tief; }
    if (fabsf(mitte - MS.eq_stand[1]) > 0.01f) { MS.gl = bq_entwurf(2, 300, 1.2f, mitte, MS.sr); MS.eq_stand[1] = mitte; }
    if (fabsf(luft - MS.eq_stand[2]) > 0.01f) { MS.hs = bq_entwurf(4, 10000, 0.7f, luft, MS.sr); MS.eq_stand[2] = luft; }
    float T = MS.ist[MA_ZIEL];
    /* Kleber: RMS, 2 : 1, Schwelle über der Ziel-Lautheit, höchstens wenige dB */
    {
        float kl = MS.ist[MA_KLEBER], db = 10.0f * lg10(MS.kl_det + 1e-12f), thr = T + 5.0f - 6.0f * kl, knie = 3.0f;
        float ueber = db - thr, soll;
        if (ueber <= -knie) soll = 0; else if (ueber >= knie) soll = ueber * 0.5f; else { float u = ueber + knie; soll = 0.5f * u * u / (4 * knie); }
        float maxg = 1.0f + 4.0f * kl; if (soll > maxg) soll = maxg;
        float a = soll > MS.kl_gr ? 1.0f - expf(-(float)MS_KT / (MS.sr * 0.02f)) : 1.0f - expf(-(float)MS_KT / (MS.sr * 0.25f));
        MS.kl_gr += (soll - MS.kl_gr) * a;
        float g = db_zu(-MS.kl_gr * (kl > 0.01f ? 1.0f : kl * 100.0f));
        MS.kl_gs = (g - MS.kl_g) / MS_KT;
    }
    /* drei Bänder: Schwelle folgt dem mittleren Pegel des Bandes (3 s) – was herausspringt, wird eingefangen */
    {
        static const float ATT[3] = { 0.012f, 0.006f, 0.003f }, REL[3] = { 0.18f, 0.12f, 0.08f }, RAT[3] = { 1.5f, 1.0f, 1.0f };
        float mb = MS.ist[MA_MEHRBAND], km = 1.0f - expf(-(float)MS_KT / (MS.sr * 3.0f));
        for (int b = 0; b < 3; b++) {
            float db = 10.0f * lg10(MS.bdet[b] + 1e-12f);
            if (db > -60.0f) MS.bmit[b] += (db - MS.bmit[b]) * km;
            float ratio = 1.0f + 2.0f * mb * RAT[b], ueber = db - (MS.bmit[b] + 2.0f);
            float soll = ueber > 0 ? ueber * (1.0f - 1.0f / ratio) : 0.0f, maxg = 6.0f * mb; if (soll > maxg) soll = maxg;
            float a = soll > MS.bgr[b] ? 1.0f - expf(-(float)MS_KT / (MS.sr * ATT[b])) : 1.0f - expf(-(float)MS_KT / (MS.sr * REL[b]));
            MS.bgr[b] += (soll - MS.bgr[b]) * a;
            float ziel = db_zu(-MS.bgr[b] + (b == 0 ? 1.0f * mb : 0.0f));      /* der Bass bekommt etwas zurück: voll und stetig */
            MS.bgs[b] = (ziel - MS.bg[b]) / MS_KT;
        }
        MS.ob_k = 0.25f / (MS.ob_env + 1e-3f);                                  /* Obertöne: das Band immer gleich stark angefahren */
    }
    /* Sättigung: Pegel unabhängig vom Ziel (Eingang auf etwa −18 dBFS RMS bezogen), Wärme fährt sie stärker an */
    {
        float st = clampf(MS.ist[MA_SAETT] * (0.4f + 1.2f * MS.ist[MA_WAERME]), 0, 1);
        MS.s_a = db_zu(-18.0f - T); MS.s_d = 1.0f + 3.0f * st; MS.s_b = 0.12f * st;
        float b = MS.s_b, e = 1e-3f, d1 = (sat(e + b) - sat(b - e)) / (2 * e);   /* Steigung der Kennlinie am Arbeitspunkt */
        MS.s_n = 1.0f / (d1 > 0.05f ? d1 : 0.05f);
    }
    MS.breite = MS.ist[MA_PBREITE] * (0.6f + 0.8f * MS.ist[MA_BREITE]);
    ms_rollen();
    {   /* Mono-Wächter: Ziel-Verstärkung der Seite (schnell zurück, langsam wieder auf) */
        float ziel = MS.ws > 0.5f * MS.wm && MS.ws > 1e-12f ? sqrtf(0.5f * MS.wm / MS.ws) : 1.0f;
        float a = ziel < MS.wg ? 1.0f - expf(-(float)MS_KT / (MS.sr * 0.06f)) : 1.0f - expf(-(float)MS_KT / (MS.sr * 0.6f));
        MS.wg += (ziel - MS.wg) * a;
        if (!(MS.wg > 0.05f && MS.wg <= 1.0f)) MS.wg = MS.wg > 1.0f ? 1.0f : 0.05f;
        if (MS.wm < 1e-20f) MS.wm = 0;
        if (MS.ws < 1e-20f) MS.ws = 0;
    }
    bq_null(&MS.eq[0][0]); bq_null(&MS.eq[1][0]); for (int c = 0; c < 2; c++) for (int j = 0; j < 4; j++) bq_null(&MS.eq[c][j]);
    for (int c = 0; c < 2; c++) { for (int j = 0; j < 9; j++) bq_null(&MS.xz[c][j]); bq_null(&MS.obz[c]); for (int j = 0; j < 2; j++) { bq_null(&MS.kein[c][j]); bq_null(&MS.kaus[c][j]); } }
    for (int j = 0; j < 5; j++) bq_null(&MS.wz[j]);
    bq_null(&MS.nyqz[0]); bq_null(&MS.nyqz[1]);
    if (MS.kl_det < 1e-20f) MS.kl_det = 0;
    for (int b = 0; b < 3; b++) if (MS.bdet[b] < 1e-20f) MS.bdet[b] = 0;
}

/* Lautheit: alle 100 ms ein Block – kurzzeitig (3 s) für die Anzeige und die Nachregelung, Eingang lang (≈ 8 s) für die Verstärkung */
static void ms_block_fertig(void) {
    float e_aus = (float)(MS.e_aus / MS.blen), e_ein = (float)(MS.e_ein / MS.blen);
    MS.e_aus = MS.e_ein = 0; MS.bn = 0;
    MS.bl_aus[MS.bi] = e_aus; MS.g_hist[MS.bi] = MS.g_db;                      /* zu jedem Block auch die Verstärkung, mit der er klang */
    MS.bi = (MS.bi + 1) % 30; if (MS.bv < 30) MS.bv++;
    double s = 0; for (int i = 0; i < MS.bv; i++) s += MS.bl_aus[i];
    MS.lufs_st = -0.691f + 10.0f * lg10((float)(s / MS.bv) + 1e-12f);
    MS.bl_ein[MS.bj] = e_ein; MS.bj = (MS.bj + 1) & 3;
    float mom_ein = -0.691f + 10.0f * lg10(0.25f * (MS.bl_ein[0] + MS.bl_ein[1] + MS.bl_ein[2] + MS.bl_ein[3]) + 1e-12f);
    float T = MS.ziel[MA_ZIEL];
    if (mom_ein > -55.0f) {
        if (!MS.lein_da) { MS.lein_lang = mom_ein; MS.lein_da = 1; MS.schnell = 40; }
        else if (mom_ein > MS.lein_lang - 12.0f) {                             /* leise Pausen zählen nicht (wie das relative Tor in R128) */
            /* Wird es lauter, folgt die lange Lautheit schnell (rund 2 s), wird es leiser, langsam (rund 12 s) – ab 1.49.
               Vorher war beides gleich (8 s): dadurch stand die Verstärkung in einem Intro, das sich aufbaut, sekundenlang
               um Grade zu hoch, und das Intro lief in den Begrenzer. Langsam zurück heißt: ein leiser Teil bleibt leise. */
            float a = mom_ein > MS.lein_lang ? (MS.schnell > 0 ? 0.25f : 1.0f / 20.0f) : 1.0f / 120.0f;
            float lin = db_zu(MS.lein_lang) * db_zu(MS.lein_lang), neu = db_zu(mom_ein) * db_zu(mom_ein);
            MS.lein_lang = 10.0f * lg10(lin + (neu - lin) * a + 1e-12f);
        }
        /* Nachregelung am Ausgang: was die Kette (EQ, Sättigung, Kleber, Begrenzer) im Beharrungszustand wegnimmt.
           Sie darf nur rechnen, wenn die Verstärkung selbst ruhig steht (ab 1.49): lufs_st mittelt über 3 s, und solange die
           Verstärkung in diesen 3 s noch um mehr als G_RUHIG dB gewandert ist, sagt der Abstand zum Ziel nichts über die Kette,
           sondern nur, dass die Regelung noch einschwingt. Genau das hat die Intros aufgeblasen: am Anfang eines Tracks ist der
           Ausgang leise, WEIL die Verstärkung noch steigt – korr las das als Verlust und legte bis zu +9 dB darauf. */
        float g_weg = MS.g_db - MS.g_hist[MS.bi];                                /* MS.bi zeigt schon auf den ältesten Eintrag (30 Blöcke = 3 s) */
        if (g_weg < 0) g_weg = -g_weg;
        if (MS.mix > 0.5f && MS.bv >= 30 && MS.lufs_st > T - 12.0f && g_weg <= MS_G_RUHIG)
            MS.korr = clampf(MS.korr + 0.02f * (T - MS.lufs_st), -6.0f, 9.0f);
        if (MS.schnell > 0) MS.schnell -= 1;
    }
    if (MS.lein_da) {
        /* Die Verstärkung hebt nichts mehr beliebig weit an (ab 1.49): höchstens so weit, dass eine Summe von −24 dBFS das Ziel
           gerade erreicht. Was leiser ist als das (ein Intro aus einem einzelnen Klang, eine stumm geschaltete Bühne), bleibt
           entsprechend leise – statt mit +22 dB auf Drop-Lautheit gezogen zu werden und beim ersten vollen Takt in den Begrenzer
           zu rennen. Und sie geht schnell herunter (die Musik kommt), aber langsam herauf (ein leiser Teil bleibt leise). */
        float soll = clampf(T - MS.lein_lang + MS.korr, -20.0f, T + 24.0f), d = soll - MS.g_db;
        float ab = MS.schnell > 0 ? 1.0f : 0.8f, auf = MS.schnell > 0 ? 1.0f : 0.2f;
        MS.g_db += clampf(d, -ab, auf);
    }
    float ziel = db_zu(MS.g_db);
    MS.g_schritt = (ziel - MS.g_lin) / MS.blen;
}

/* Begrenzer mit Vorschau: True-Peak (vierfach überabgetastete Zwischenwerte) → nötige Verstärkung → Minimum über L halten →
   Release → gleitender Mittelwert über L. So ist die Verstärkung an jeder Spitze schon unten, wenn sie ankommt, und ändert
   sich nur weich. Laufzeit L + 7 Werte. */
static inline void ms_begrenzen(float *l, float *r) {
    int L = MS.L;
    *l = bq(&MS.nyq, &MS.nyqz[0], *l); *r = bq(&MS.nyq, &MS.nyqz[1], *r);
    for (int c = 0; c < 2; c++) { float *x = MS.lx[c]; for (int i = 0; i < MS_TPN - 1; i++) x[i] = x[i + 1]; x[MS_TPN - 1] = c ? *r : *l; }   /* (ohne memmove: die Handy-Fassung kennt es nicht) */
    float p = 0, fmax = 0;
    for (int c = 0; c < 2; c++) for (int j = 0; j < MS_TPN; j++) { float a = fabsf(MS.lx[c][j]); if (a > fmax) fmax = a; }
    if (fmax * MS.tp_summe <= MS.decke) p = fabsf(MS.lx[0][7]) > fabsf(MS.lx[1][7]) ? fabsf(MS.lx[0][7]) : fabsf(MS.lx[1][7]);   /* kann nirgends über die Decke */
    else for (int c = 0; c < 2; c++) {
        const float *x = MS.lx[c];
        float a = fabsf(x[7]); if (a > p) p = a;
        a = fabsf(x[8]); if (a > p) p = a;
        for (int q = 0; q < 3; q++) {
            const float *h = MS.tp[q];
            float v = 0; for (int j = 0; j < MS_TPN; j++) v += h[j] * x[j];
            v = fabsf(v); if (v > p) p = v;
        }
    }
    /* Zwischenwerte zwischen x[7] und x[8] – die nötige Verstärkung gilt für beide Nachbarn */
    float g = p > MS.decke ? MS.decke / p : 1.0f;
    /* Minimum der letzten L Werte: Warteschlange, vorn steht immer das kleinste (größere davor fliegen beim Anhängen raus) */
    long long pos = MS.lpos++;
    const int Q = MS_LMAX + 2;
    while (MS.hq_e != MS.hq_a) { int j = (MS.hq_e + Q - 1) % Q; if (MS.hq_v[j] >= g) MS.hq_e = j; else break; }
    MS.hq_v[MS.hq_e] = g; MS.hq_i[MS.hq_e] = pos; MS.hq_e = (MS.hq_e + 1) % Q;
    while (pos - MS.hq_i[MS.hq_a] >= L) MS.hq_a = (MS.hq_a + 1) % Q;
    float halt = MS.hq_v[MS.hq_a];
    float env = MS.lenv + (1.0f - MS.lenv) * MS.lrel; if (env > halt) env = halt; MS.lenv = env;
    MS.box_s += env - MS.box[MS.box_i]; MS.box[MS.box_i] = env; if (++MS.box_i >= L) MS.box_i = 0;
    if ((pos & 4095) == 0) { double s = 0; for (int i = 0; i < L; i++) s += MS.box[i]; MS.box_s = s; }
    float gg = (float)(MS.box_s / L); if (gg > 1) gg = 1;
    /* verzögertes Signal: x[7] ist 8 Werte alt, dazu L − 1 */
    int w = MS.lw, rd = (w - (L - 1) + MS_LMAX + 8) % (MS_LMAX + 8);
    MS.ldl[0][w] = MS.lx[0][7]; MS.ldl[1][w] = MS.lx[1][7]; MS.lw = (w + 1) % (MS_LMAX + 8);
    float yl = MS.ldl[0][rd] * gg, yr = MS.ldl[1][rd] * gg;
    float gr = -zu_db(gg); if (gr > MS.l_gr_max) MS.l_gr_max = gr;
    *l = clampf(yl, -MS.decke, MS.decke); *r = clampf(yr, -MS.decke, MS.decke);
}

static inline void ms_schieben(float *v, float neu) { for (int i = MS_OS - 1; i > 0; i--) v[i] = v[i - 1]; v[0] = neu; }
/* Sättigung, zweifach überabgetastet (Halbband-Filter hin und zurück) – Laufzeit MS_OSD. Der Eingang steht schon in osx. */
static inline float ms_os(int c) {
    const float *h = MS.hb, *xb = MS.osx[c];
    float ug = 0; for (int i = 0; i < MS_OS; i++) ug += h[i] * xb[i];
    ug *= 2.0f; float uu = xb[7];                                 /* gerade: Filter, ungerade: nur der mittlere Abgriff (0,5 · 2) */
    float d = MS.s_d * MS.s_a, b = MS.s_b, nm = MS.s_n / d, s0 = sat(b);
    float we = (sat(ug * d + b) - s0) * nm, wo = (sat(uu * d + b) - s0) * nm;
    float *e = MS.ose[c], *o = MS.oso[c];
    ms_schieben(e, we); ms_schieben(o, wo);
    float y = 0.5f * o[8];
    for (int i = 0; i < MS_OS; i++) y += h[i] * e[i];
    return y;
}
/* einfache Stufe: Polynom (nur 2. und 3. Oberton – faltet kaum zurück), gleich lang verzögert wie die überabgetastete */
static inline float ms_poly(int c) {
    float d = MS.s_d * MS.s_a, b = MS.s_b, z = clampf(MS.osx[c][MS_OSD] * d + b, -1.5f, 1.5f);
    float sl = 1.0f - b * b / 2.25f; if (sl < 0.2f) sl = 0.2f;
    return ((z - z * z * z / 6.75f) - (b - b * b * b / 6.75f)) / (d * sl);
}

/* Die Kette für einen Stereo-Wert (Eingang: Summe nach der Gleichanteil-Sperre) */
static inline void ms_kette(float *pl, float *pr) {
    float l = *pl * MS.g_lin, r = *pr * MS.g_lin;
    /* EQ */
    l = bq(&MS.hs, &MS.eq[0][3], bq(&MS.gl, &MS.eq[0][2], bq(&MS.ls, &MS.eq[0][1], bq(&MS.hp, &MS.eq[0][0], l))));
    r = bq(&MS.hs, &MS.eq[1][3], bq(&MS.gl, &MS.eq[1][2], bq(&MS.ls, &MS.eq[1][1], bq(&MS.hp, &MS.eq[1][0], r))));
    /* Kleber */
    MS.kl_det += (0.5f * (l * l + r * r) - MS.kl_det) * 0.0007f;                 /* RMS über rund 30 ms */
    MS.kl_g += MS.kl_gs; l *= MS.kl_g; r *= MS.kl_g;
    float voll = MS.stufe;
    /* drei Bänder */
    if (voll > 0.0f) {
        float x[2] = { l, r }, y[2], bd[3] = { 0, 0, 0 };
        for (int c = 0; c < 2; c++) {
            BqZ *z = MS.xz[c];
            float lo = bq(&MS.x1t, &z[1], bq(&MS.x1t, &z[0], x[c]));
            float re = bq(&MS.x1h, &z[3], bq(&MS.x1h, &z[2], x[c]));
            float mi = bq(&MS.x2t, &z[5], bq(&MS.x2t, &z[4], re));
            float hi = bq(&MS.x2h, &z[7], bq(&MS.x2h, &z[6], re));
            lo = bq(&MS.ap2, &z[8], lo);                                        /* Bass durch denselben Phasengang wie die Weiche oben */
            float lq = lo * lo, mq = mi * mi, hq = hi * hi;
            bd[0] = lq > bd[0] ? lq : bd[0]; bd[1] = mq > bd[1] ? mq : bd[1]; bd[2] = hq > bd[2] ? hq : bd[2];
            /* Bass-Obertöne: was unten liegt, bekommt hörbare Obertöne (100–600 Hz) – Bass auch auf kleinen Boxen */
            float ob = MS.ist[MA_OBERTON] * (0.4f + 0.8f * MS.ist[MA_WAERME]);
            if (ob > 0.001f) {
                float bb = lo * MS.ob_k, d_ = sat(3.0f * bb) / 3.0f - bb * 0.82f + 0.35f * bb * bb;
                lo += ob * 0.5f * bq(&MS.ob_hp, &MS.obz[c], d_) / MS.ob_k;
            }
            y[c] = lo * MS.bg[0] + mi * MS.bg[1] + hi * MS.bg[2];
        }
        for (int b = 0; b < 3; b++) { MS.bdet[b] += (bd[b] - MS.bdet[b]) * (b == 0 ? 0.0012f : 0.003f); MS.bg[b] += MS.bgs[b]; }
        { float a = sqrtf(bd[0]); MS.ob_env += (a - MS.ob_env) * (a > MS.ob_env ? 0.002f : 0.00005f); }
        if (voll < 1.0f) { l += voll * (y[0] - l); r += voll * (y[1] - r); }
        else { l = y[0]; r = y[1]; }
    }
    /* Band / Röhre */
    {
        float *x0 = MS.osx[0], *x1 = MS.osx[1];
        ms_schieben(x0, l); ms_schieben(x1, r);
        if (voll >= 1.0f) { l = ms_os(0); r = ms_os(1); }
        else if (voll <= 0.0f) { l = ms_poly(0); r = ms_poly(1); }
        else { float a = ms_os(0), b = ms_os(1); l = ms_poly(0); r = ms_poly(1); l += voll * (a - l); r += voll * (b - r); }
        /* Gleichanteil der unsymmetrischen Kennlinie wieder weg (Hochpass bei 5 Hz) */
        float gs = 1.0f - 2.0f * PI * 5.0f / MS.sr;
        float yl = l - MS.dcx[0] + gs * MS.dcy[0], yr = r - MS.dcx[1] + gs * MS.dcy[1];
        MS.dcx[0] = l; MS.dcx[1] = r; MS.dcy[0] = yl; MS.dcy[1] = yr; l = yl; r = yr;
    }
    /* Breite: M/S – Seite unter 120 Hz weg (mono, steiler Hochpass bei 150 Hz), über 200 Hz breiter oder schmaler */
    {
        float mi = 0.5f * (l + r), si = 0.5f * (l - r);
        float hs = bq(&MS.w120, &MS.wz[3], bq(&MS.w120, &MS.wz[2], bq(&MS.w120, &MS.wz[1], bq(&MS.w120, &MS.wz[0], si))));
        si += MS.ist[MA_MONO] * (hs - si);
        si += (MS.breite - 1.0f) * bq(&MS.w200, &MS.wz[4], si);
        /* Mono-Wächter (ab 1.39): die Seite darf die Mitte nie einholen. Mitte und Seite werden über rund 0,4 s gemittelt; wird die
           Seite stärker als −3 dB unter der Mitte (das entspräche einer Stereo-Korrelation unter etwa 0,3), nimmt der Regeltakt
           sie weich zurück. So bleibt jeder Track mono-fest – egal wie viel Hall, Breite und Echo zusammenkommen. */
        MS.wm += (mi * mi - MS.wm) * 5.2e-5f; MS.ws += (si * si - MS.ws) * 5.2e-5f;
        si *= MS.wg;
        l = mi + si; r = mi - si;
    }
    *pl = l; *pr = r;
}

/* Ein Wert der Summe durch das Mastering (je Wert im Ton-Rückruf). ein: Summe nach der Gleichanteil-Sperre;
   l, r: kommen als unbearbeiteter Weg (Kleber + alter Begrenzer) und gehen als Ergebnis – beide Wege gleich lang verzögert. */
static inline void ms_wert(float ein_l, float ein_r, float *l, float *r) {
    if (MS.kt-- <= 0) { MS.kt = MS_KT - 1; ms_regeln(); }
    /* wilde Werte (ein Filter, der kurz aufschwingt) nie in die Messung und die Regelung lassen – der alte Weg begrenzt sie */
    ein_l = ein_l > -4.0f && ein_l < 4.0f ? ein_l : (ein_l >= 4.0f ? 4.0f : (ein_l <= -4.0f ? -4.0f : 0.0f));
    ein_r = ein_r > -4.0f && ein_r < 4.0f ? ein_r : (ein_r >= 4.0f ? 4.0f : (ein_r <= -4.0f ? -4.0f : 0.0f));
    {   /* Lautheit am Eingang (vor der Verstärkung) */
        float a = bq(&MS.k2, &MS.kein[0][1], bq(&MS.k1, &MS.kein[0][0], ein_l)), b = bq(&MS.k2, &MS.kein[1][1], bq(&MS.k1, &MS.kein[1][0], ein_r));
        MS.e_ein += a * a + b * b;
    }
    float ziel = MS.ziel[MA_AN];
    if (MS.mix != ziel) { float mx = 1.0f / (0.08f * MS.sr); MS.mix += clampf(ziel - MS.mix, -mx, mx); }
    int w = MS.vw, rd = (w - MS.vlat + MS_VMAX) % MS_VMAX;
    MS.vd[0][w] = *l; MS.vd[1][w] = *r; MS.vw = (w + 1) % MS_VMAX;
    float tl = MS.vd[0][rd], tr = MS.vd[1][rd];
    MS.g_lin += MS.g_schritt;
    if (MS.mix > 0.0f) {
        float wl = ein_l, wr = ein_r;
        ms_kette(&wl, &wr);
        tl += MS.mix * (wl - tl); tr += MS.mix * (wr - tr);
    }
    /* Begrenzer (True-Peak, Vorschau) hinter dem Überblenden: auch der unbearbeitete Weg und jedes Umschalten bleiben unter −1 dBTP */
    ms_begrenzen(&tl, &tr);
    *l = tl; *r = tr;
    {   /* Lautheit und Spitze am Ausgang */
        float a = bq(&MS.k2, &MS.kaus[0][1], bq(&MS.k1, &MS.kaus[0][0], tl)), b = bq(&MS.k2, &MS.kaus[1][1], bq(&MS.k1, &MS.kaus[1][0], tr));
        MS.e_aus += a * a + b * b;
        float p = fabsf(tl) > fabsf(tr) ? fabsf(tl) : fabsf(tr); if (p > MS.spitze) MS.spitze = p;
    }
    if (++MS.bn >= MS.blen) ms_block_fertig();
}

/* weiche Grenze für den Mikro-Gain: bis 0,9 unverändert, darüber sanft gegen 1,0 */
static inline float weich_grenze(float x) {
    float a = fabsf(x);
    if (a <= 0.9f) return x;
    float y = 0.9f + 0.1f * tanhf((a - 0.9f) * 10.0f);
    return x < 0 ? -y : y;
}

/* Lückenfahne (ab 1.18): solange Musik läuft, wird es nie ganz still. Gewollte Lücken (Echo-Loch, Version ohne Kick, Drop-outs,
   Pausen, Stille vor dem Drop) dürfen auf der Bühne nie wie ein abreißender Ton klingen. Ein eigener, langer Nachhall hört immer
   mit (die fertige Summe, unter 150 Hz abgeschnitten); fällt die Summe länger als 30 ms unter −36 dBFS, blendet sein Ausklang ein
   und hält den Pegel bei rund −33 dBFS RMS – eine Hall-Fahne aus dem, was eben spielte. Kommt Musik zurück, geht sie in gut 0,1 s
   weg. Bei Stop nie. Kostet je Wert vier Kammfilter und zwei Allpässe. */
#define LF_NC 4
#define LF_CMAX 8192
static struct {
    float sr, c[LF_NC][LF_CMAX], cs[LF_NC], a[2][2048], hp, em, eml, emr, ef, es, g, kh, kem, kef, kes, kauf, kab;
    int cn[LF_NC], ci[LF_NC], an[2], ai[2], still, warte;
} LF;
static const float LF_SCHWELLE = 2.5e-4f;                    /* −36 dBFS (Leistung, 25 ms): darunter gilt es als Lücke */
static const float LF_SOLL = 5.0e-4f;                        /* −33 dBFS RMS: so laut hält die Fahne die Lücke */
static const float LF_GMAX = 300.0f;                         /* höchstens +50 dB auf den Ausklang */
static void lf_init(float sr) {
    static const int cl[LF_NC] = {1557, 1617, 1491, 1422}, al[2] = {556, 441};
    memset(&LF, 0, sizeof(LF));
    LF.sr = sr;
    for (int j = 0; j < LF_NC; j++) { int n = (int)(cl[j] * sr / 44100.0f * 1.6f); LF.cn[j] = n < 16 ? 16 : (n > LF_CMAX ? LF_CMAX : n); }
    for (int j = 0; j < 2; j++) { int n = (int)(al[j] * sr / 44100.0f); LF.an[j] = n < 8 ? 8 : (n > 2048 ? 2048 : n); }
    LF.kh = 1.0f - expf(-2.0f * PI * 150.0f / sr);
    LF.kem = 1.0f - expf(-1.0f / (0.025f * sr)); LF.kef = 1.0f - expf(-1.0f / (0.06f * sr)); LF.kes = 1.0f - expf(-1.0f / (0.004f * sr));
    LF.kauf = 1.0f - expf(-1.0f / (0.03f * sr)); LF.kab = 1.0f - expf(-1.0f / (0.12f * sr));
    LF.warte = (int)(0.03f * sr);
}
float tm_luecke_pegel(void) { return LF.g; }
static inline void luecke(float *l, float *r) {
    if (LF.sr != E.sr) lf_init(E.sr);
    float x = 0.5f * (*l + *r);
    LF.hp += (x - LF.hp) * LF.kh;
    float ein = (x - LF.hp) * 0.04f + 1e-18f, acc = 0;
    for (int j = 0; j < LF_NC; j++) {
        float y = LF.c[j][LF.ci[j]];
        LF.cs[j] = y * 0.7f + LF.cs[j] * 0.3f;
        LF.c[j][LF.ci[j]] = ein + LF.cs[j] * 0.955f;
        if (++LF.ci[j] >= LF.cn[j]) LF.ci[j] = 0;
        acc += y;
    }
    for (int j = 0; j < 2; j++) {
        float bo = LF.a[j][LF.ai[j]], y = bo - acc;
        LF.a[j][LF.ai[j]] = acc + bo * 0.5f;
        if (++LF.ai[j] >= LF.an[j]) LF.ai[j] = 0;
        acc = y;
    }
    LF.em += (x * x - LF.em) * LF.kem;
    LF.eml += (*l * *l - LF.eml) * LF.kef; LF.emr += (*r * *r - LF.emr) * LF.kef;      /* Lage der Musik: die Fahne steht, wo sie klang */
    LF.ef += (acc * acc - LF.ef) * LF.kef;
    LF.es += (acc * acc - LF.es) * LF.kes;
    if (E.playing && LF.em < LF_SCHWELLE) { if (LF.still < LF.warte) LF.still++; } else LF.still = 0;
    float ziel = 0;
    if (LF.still >= LF.warte) { ziel = sqrtf(LF_SOLL / (LF.ef + 1e-12f)); if (ziel > LF_GMAX) ziel = LF_GMAX; }
    LF.g += (ziel - LF.g) * (ziel > LF.g ? LF.kauf : LF.kab);
    if (LF.g > 1e-4f) {                                       /* nie lauter als die Fahne sein soll – auch wenn die Musik zurückkommt */
        float g = LF.g, gk = sqrtf(2.0f * LF_SOLL / (LF.es + 1e-12f)); if (gk < g) g = gk;
        float o = clampf(acc * g, -0.06f, 0.06f), mi = 0.5f * (LF.eml + LF.emr) + 1e-9f;      /* ganz still: in der Mitte */
        /* Die Fahne kommt HINTER dem Begrenzer dazu: kehrt die Musik laut zurück, während sie noch ausklingt (gut 0,1 s), läge die
           Summe sonst über der Decke (bis 1.33: bis −0,6 dBFS statt höchstens −1). Sie bekommt nur den Platz, der unter der Decke frei ist. */
        float decke = MS.aktiv ? MS.decke : 0.89f;
        float fl = decke - fabsf(*l), fr = decke - fabsf(*r); if (fl < 0) fl = 0; if (fr < 0) fr = 0;
        *l += clampf(o * sqrtf((LF.eml + 1e-9f) / mi), -fl, fl); *r += clampf(o * sqrtf((LF.emr + 1e-9f) / mi), -fr, fr);
    }
}

static void render(int n, int off, const float *inL, const float *inR, float *oL, float *oR) {
    static float b[CH], sd[CH], sr_[CH], sx[CH], sb[CH];      /* sb: Breiten-Weg (ab 1.39) */
    static float busB[2][CH], busM[2][CH];                     /* Bus-Gruppen fürs Mastering: Bass (Spur 5) und Musik (Spur 6, 7) */
    float sr = E.sr;
    memset(sd, 0, n * sizeof(float)); memset(sr_, 0, n * sizeof(float)); memset(sx, 0, n * sizeof(float)); memset(sb, 0, n * sizeof(float));
    memset(busB, 0, sizeof(busB)); memset(busM, 0, sizeof(busM)); memset(MS.kick, 0, n * sizeof(float));
    for (int i = 0; i < n; i++) { oL[off + i] = 0; oR[off + i] = 0; }
    float sc_coef = expf(-1.0f / (sr * (0.03f + 0.4f * E.g[G_SC_TIME])));
    float sc0 = E.sc; E.sc *= powf(sc_coef, n);
    regie_gleiten(n);
    if (ZS.an) zw_regler();
    float sh_hoch = 1.0f - expf(-2 * PI * clampf(6500.0f * exp2f((MS.ist[MA_SHELL] - SHELL_GRUND) * 2.5f), 2500.0f, 0.42f * sr) / sr);
    for (int ti = 0; ti < NV; ti++) {
        Trk *t = &E.t[ti];
        if (ti == ZW ? !(ZS.an || t->active || t->sv[0].on || t->sv[1].on) : (ti >= XW && !(t->active || t->sv[0].on || t->sv[1].on))) continue;
        int tr = ti < NT ? ti : ti == ZW ? 5 : EX.leit[ti - XW];    /* (Extra-Spuren: die ihrer Leitspur) · die zweite Stimme (ti = ZW) gehört zur Melodie: deren Regie-Versätze, Bus und Breite */
        int any = 0;
        if (t->p[P_TYPE] < 0.5f) {
            for (int v = 0; v < 2; v++) {
                SVoice *s = &t->sv[v];
                if (!s->on) continue;
                int slot = s->slot;
                const float *d = (slot >= 0 && slot < NSAMP) ? E.smp[slot] : 0; int len = d ? E.slen[slot] : 0;
                if (!d) { s->on = 0; continue; }
                if (!any) { memset(b, 0, n * sizeof(float)); any = 1; }
                /* Hoch gestimmt (ab rund +6 Halbtönen) liest die Stimme aus einer vorher gefilterten Fassung mit halber bzw. viertel
                   Abtastrate: sonst falten sich die Höhen zurück ins Hörbare – das klang bei hoch gespielten Saxofonen, Gitarren,
                   Harfen als Kratzen. */
                const float *md = d; int mlen = len; double msk = 1.0;
                if (s->rate > 2.83f && E.mip[slot][1]) { md = E.mip[slot][1]; mlen = E.mlen[slot][1]; msk = 0.25; }
                else if (s->rate > 1.41f && E.mip[slot][0]) { md = E.mip[slot][0]; mlen = E.mlen[slot][0]; msk = 0.5; }
                float dc = t->p[P_DECAY] >= 0.99f ? 1.0f : expf(-1.0f / (sr * (0.012f + 1.2f * t->p[P_DECAY] * t->p[P_DECAY])));
                for (int i = 0; i < n; i++) {
                    int ip = (int)s->pos;
                    if (ip >= len - 1) { s->on = 0; break; }
                    float x;
                    if (msk < 1.0) {
                        double mp = s->pos * msk; int mi = (int)mp;
                        if (mi >= mlen - 1) { s->on = 0; break; }
                        float mf = (float)(mp - mi); x = md[mi] + (md[mi + 1] - md[mi]) * mf;
                    } else { float fr = (float)(s->pos - ip); x = d[ip] + (d[ip + 1] - d[ip]) * fr; }
                    float gn = s->gain * s->env;
                    if (s->ton < 0.999f) { s->tz += (x - s->tz) * s->ton; x = s->tz; }     /* Leben in den Drums: ein Hauch dunkler */
                    if (s->ein < 8) gn *= (float)(++s->ein) * 0.125f;                      /* versetzter Anfang: acht Werte einblenden */
                    if (s->fade > 0) { gn *= s->fade; s->fade -= 1.0f / (0.004f * sr); if (s->fade <= 0) { s->on = 0; b[i] += x * gn * 0; break; } }
                    b[i] += x * gn; s->env *= dc; s->pos += s->rate;
                    if (s->env < 1e-4f) { s->on = 0; break; }
                }
            }
        } else if (t->active) {
            any = 1;
            const float *cr = CHORD[((int)t->p[P_CHORD]) & 7];
            double rat[4]; int no = 0;
            for (int c = 0; c < 4; c++) if (cr[c] >= 0) rat[no++] = pow(2.0, cr[c] / 12.0);
            int wave = (int)t->p[P_WAVE]; float fat = t->p[P_FAT], sub = t->p[P_SUB];
            float glc = 1.0f - expf(-1.0f / (sr * (0.012f + 0.25f * t->p[P_GLIDE])));
            float dec = t->p[P_DECAY] >= 0.99f ? 1.0f : expf(-1.0f / (sr * (0.04f + 3.0f * t->p[P_DECAY] * t->p[P_DECAY])));
            float rel = expf(-1.0f / (sr * (0.006f + 1.5f * t->p[P_REL] * t->p[P_REL])));
            float fdc = expf(-1.0f / (sr * (0.025f + 1.2f * t->p[P_FDECAY] * t->p[P_FDECAY])));
            float fan = t->p[P_FAN], fak = 1.0f - expf(-1.0f / (sr * (0.01f + 1.6f * fan * fan)));   /* Filter-Anstieg: 10 ms … 1,6 s */
            float nrm = 0.5f / sqrtf((float)no * (1.0f + fat));
            /* Weniger schrill (ab 1.46) – gemessen saß die Schärfe der Synth-Stimmen nicht im Oszillator (der ist bandbegrenzt),
               sondern im Filter: bis +28 dB Resonanz-Spitze, die mit der Hüllkurve durch 2–6 kHz fuhr, dahinter die Zerre.
                 Helligkeit  ein Regler für alle Synth-Stimmen (Grundwert 0,4; der Bass folgt nur halb)
                 Lage        das Filter der Melodie (und der zweiten Stimme) geht mit der Tonhöhe ein Stück mit: tiefe Töne schnarren
                             weniger, hohe werden nicht dumpf. Über c'' wird jede Synth-Stimme je Oktave 1,5 dB leiser – der Bass
                             bleibt, wie er ist, Flächen und Akkorde behalten ihr Filter
                 Resonanz    gedeckelt: unten darf sie beißen (bis +15 dB), je weiter das Filter offen ist, desto weniger */
            float sh_cut = (MS.ist[MA_SHELL] - SHELL_GRUND) * 0.35f * (tr == 4 ? 0.5f : 1.0f)
                           + (wave == 3 ? 0.05f : 0.0f);     /* (das Dreieck hat kaum Obertöne: sein Filter steht ein Stück weiter offen) */
            float lage = (t->lastmidi - 72.0f) / 12.0f;
            float lage_cut = tr != 5 ? 0.0f : clampf(0.3f * 0.105f * (lage + 0.5f), -0.04f, 0.03f);
            if (tr != 4 && lage > 1.0f) lage_cut -= 0.05f * (lage > 3.0f ? 2.0f : lage - 1.0f);    /* über c''' schließt das Filter wieder: ganz oben nie grell */
            float lage_ziel = (tr != 4 && lage > 0) ? exp2f(-0.25f * (lage > 3.0f ? 3.0f : lage)) : 1.0f;
            if (t->lage_g <= 0) t->lage_g = lage_ziel;
            for (int i = 0; i < n; i++) {
                if (t->fcount-- <= 0) {
                    t->fcount = 15;
                    float cz = clampf(t->p[P_CUT] + sh_cut + lage_cut + RV(tr, RV_CUT) + (tr >= 4 ? 0.07f * E.g[G_LEBEN] * leben_welle(tr, 0) : 0.0f), 0.02f, 1.0f);
                    int wb = (int)(t->p[P_WOB] + 0.5f);
                    if (wb > 0) {                            /* Wobble: Filter-LFO im Takt (½ … ⅟₃₂, auch Triolen) – der Dubstep-Bass */
                        static const double PER[8] = {1, 8, 4, 2, 4.0 / 3.0, 1, 2.0 / 3.0, 0.5};
                        t->wph += 16.0 * E.inc / PER[wb & 7]; if (t->wph >= 1e6) t->wph = 0;
                        float lfo = 0.5f + 0.5f * cosf(2 * PI * (float)(t->wph - floor(t->wph)));
                        cz = clampf(cz * (0.1f + 0.9f * lfo), 0.02f, 1.0f);
                        t->cut_s += (cz - t->cut_s) * 0.5f;  /* schneller folgen, sonst verschmiert der LFO */
                    } else
                    t->cut_s += (cz - t->cut_s) * 0.12f;
                    float ce = t->cut_s + t->p[P_ENVMOD] * t->fenv * (fan > 0.01f ? t->fan_x : 1.0f) * (0.55f + 0.25f * t->acc);
                    float re = clampf(t->p[P_RES] + RV(tr, RV_RES), 0, 0.97f) + 0.12f * t->acc;
                    float rmax = 0.92f - 0.27f * clampf((ce - 0.55f) / 0.3f, 0, 1);      /* bis ~1 kHz voll, ab ~8 kHz nur noch +3 dB */
                    svf_set(ce, re < rmax ? re : rmax, &t->g, &t->k);
                    t->lage_g += (lage_ziel - t->lage_g) * 0.03f;                         /* gleitet in rund 10 ms – kein Sprung beim Binden */
                }
                t->freq += (t->ftarget - t->freq) * glc;
                double inc = t->freq / sr; float x = 0;
                for (int c = 0; c < no; c++) {
                    double di = inc * rat[c], ph = t->ph[c];
                    if (wave == 0) x += (float)(2.0 * ph - 1.0) - blep(ph, di);
                    else if (wave == 1) { double p2 = ph + 0.5; if (p2 >= 1) p2 -= 1; x += (ph < 0.5 ? 1.0f : -1.0f) + blep(ph, di) - blep(p2, di); }
                    else if (wave == 3) x += 4.0f * fabsf((float)ph - 0.5f) - 1.0f;      /* Dreieck (ab 1.46): weich, die Obertöne fallen von selbst */
                    else x += sinf(2 * PI * (float)ph);
                    ph += di; if (ph >= 1) ph -= 1; t->ph[c] = ph;
                    if (fat > 0.01f) {
                        double d2 = di * (1.0 + 0.012 * fat), p = t->ph2[c];
                        x += fat * ((float)(2.0 * p - 1.0) - blep(p, d2)); p += d2; if (p >= 1) p -= 1; t->ph2[c] = p;   /* (auch beim Dreieck eine Säge: weicher Körper, etwas Glanz) */
                    }
                }
                x *= nrm;
                if (sub > 0.01f) { t->phs += inc * 0.5; if (t->phs >= 1) t->phs -= 1; x += sub * 0.5f * sinf(2 * PI * (float)t->phs); }
                if (t->gate) { if (t->stage == 0) { t->aenv += (1.05f - t->aenv) * 0.02f; if (t->aenv >= 1) { t->aenv = 1; t->stage = 1; } } else t->aenv *= dec; }
                else t->aenv *= rel;
                t->fenv *= fdc;
                if (fan > 0.01f) t->fan_x += (1.0f - t->fan_x) * fak;
                b[i] = svf_lp(&t->f, x, t->g, t->k, 0) * t->aenv * t->vel * (1.0f + 0.4f * t->acc) * t->lage_g;
            }
            if (t->aenv < 2e-4f && (!t->gate || t->stage == 1)) { t->active = 0; t->f.ic1 = t->f.ic2 = 0; }
        }
        if (ti == 0 && E.ks_on) {
            /* Sub-Schicht unter der Kick: ein kurzer Sinus auf dem Grundton der Tonart (zwischen 37 und 69 Hz), der mit einem kleinen
               Tonhöhen-Fall einsetzt – so trägt die Kick auch dort, wo ihre Aufnahme unten dünn ist */
            if (!any) { memset(b, 0, n * sizeof(float)); any = 1; }
            int pc = ((int)(E.g[G_ROOT] + E.g[G_TRANSPOSE]) % 12 + 12) % 12;
            float fb = 440.0f * powf(2.0f, (26 + ((pc - 2 + 12) % 12) - 69.0f) / 12.0f);
            float bpm = E.g[G_BPM] > 40 ? E.g[G_BPM] : 120, tau = 0.16f * 120.0f / bpm; if (tau < 0.07f) tau = 0.07f;
            float am = E.ks_amp * E.g[G_KICKSUB] * 0.5f;
            for (int i = 0; i < n; i++) {
                float tt = E.ks_t / sr;
                float f = fb * (1.0f + 1.4f * expf(-tt / 0.012f));
                float a = am * expf(-tt / tau) * (tt < 0.0015f ? tt / 0.0015f : 1.0f);
                b[i] += a * sinf(E.ks_ph);
                E.ks_ph += 2 * PI * f / sr; if (E.ks_ph > 2 * PI) E.ks_ph -= 2 * PI;
                E.ks_t += 1.0f;
            }
            if (E.ks_t / sr > tau * 9.0f) { E.ks_on = 0; E.ks_ph = 0; }
        }
        int fx_an = tr > 0 && (fx_jetzt[tr].art || fx_vor[tr].art);
        if (!any && fx_an && fx_jetzt[tr].art > 4) { memset(b, 0, n * sizeof(float)); any = 1; }     /* Stottern klingt auch, wo die Spur gerade schweigt */
        if (!any) continue;
        float ecut = clampf(t->p[P_CUT] + RV(tr, RV_CUT), 0.02f, 1.0f), eres = clampf(t->p[P_RES] + RV(tr, RV_RES), 0, 0.97f);
        if (t->p[P_TYPE] < 0.5f && (ecut < 0.985f || t->cut_s < 0.98f)) {
            for (int i = 0; i < n; i++) {                       /* Filter folgt dem Regler in kleinen Schritten – kein Kratzen */
                if ((i & 15) == 0) { t->cut_s += (ecut - t->cut_s) * 0.12f; svf_set(t->cut_s, eres, &t->g, &t->k); }
                b[i] = svf_lp(&t->f, b[i], t->g, t->k, 0);
            }
        } else if (t->p[P_TYPE] < 0.5f) t->cut_s = ecut;
        float dr = t->p[P_DRIVE];
        if (dr > 0.01f) { float gn = 1.0f + dr * 9.0f, nm = 1.0f / sqrtf(gn); for (int i = 0; i < n; i++) b[i] = sat(b[i] * gn) * nm; }
        if (ti == 4 && dr > 0.01f) {                            /* hinter der Zerre des Basses: das Kratzen oben weg (sanft ab rund 5 kHz) */
            float c = 1.0f - expf(-2 * PI * 5000.0f / sr), z = t->zlp;
            for (int i = 0; i < n; i++) { z += (b[i] - z) * c; b[i] = z; }
            t->zlp = z;
        } else if (tr != 4 && t->p[P_TYPE] >= 0.5f) {
            /* Synth-Stimmen (ab 1.46): sanfter Höhen-Abfall hinter Filter und Zerre – 6 dB je Oktave ab rund 6,5 kHz (Grundwert der
               Helligkeit; ganz dunkel 3,3 kHz, ganz hell 18 kHz). Nimmt das Zischeln, das die Zerre aus der Resonanz macht. */
            float z = t->hoch_z;
            for (int i = 0; i < n; i++) { z += (b[i] - z) * sh_hoch; b[i] = z; }
            t->hoch_z = fabsf(z) < 1e-15f ? 0 : z;
        }
        if (t->p[P_TYPE] < 0.5f && t->p[P_SUB] > 0.01f && t->subf > 0) {
            /* Sub-Schicht unter einem Sample-Bass: folgt der Hüllkurve der Aufnahme, damit kurze Töne kurz bleiben */
            float am = t->p[P_SUB] * 1.3f, ph = t->subph, ev = t->subenv, inc = 2 * PI * t->subf / sr;
            for (int i = 0; i < n; i++) {
                float a = fabsf(b[i]); ev += (a - ev) * (a > ev ? 0.02f : 0.0012f);
                b[i] += am * ev * sinf(ph); ph += inc; if (ph > 2 * PI) ph -= 2 * PI;
            }
            t->subph = ph; t->subenv = ev;
        }
        if (t->p[P_TIEF] > 20.0f) {                             /* Hochpass (12 dB je Oktave): unter Melodie und Fläche Platz für Kick und Bass */
            float g2, k2 = 1.414f; g2 = tanf(PI * clampf(t->p[P_TIEF], 20.0f, 400.0f) / sr);
            for (int i = 0; i < n; i++) { float h; svf_lp(&t->hf, b[i], g2, k2, &h); b[i] = h; }
        }
        float lb = clampf(E.g[G_LEBEN], 0, 1);
        float vziel = (zu_still >> tr & 1) ? 0.0f : t->p[P_VOL] * RV(tr, RV_VOL), pan = t->p[P_PAN] + RV(tr, RV_PAN);
        float ds = clampf(t->p[P_DLY] + RV(tr, RV_DLY), 0, 1), rs = clampf(t->p[P_REV] + RV(tr, RV_REV), 0, 1);
        if (fx_an) fx_spur(ti, tr, b, n, &ds, &rs);
        if (lb > 0.001f && ti != 0 && ti != 4) {               /* Kick und Bass bleiben stehen – sie tragen */
            ds *= 1.0f + 0.5f * lb * leben_welle(tr, 1);
            rs *= 1.0f + 0.4f * lb * leben_welle(tr, 2);
            if (ti == 2 || ti == 3 || ti == 7) { pan += 0.22f * lb * leben_welle(ti, 3); vziel *= 1.0f + 0.1f * lb * leben_welle(ti, 4); }
        }
        pan = clampf(pan, -1, 1);
        float pl = sqrtf(0.5f * (1 - pan)) * 1.4142f, pr = sqrtf(0.5f * (1 + pan)) * 1.4142f;
        float sca = t->p[P_SC], sc = sc0, pk = t->peak, vol = t->vol_s, xs = t->p[P_FX2]; float e4 = 0; float en = 0, bw = MS.br[tr];
        if ((zu_still_vorher >> tr & 1) && !(zu_still >> tr & 1)) vol = vziel;      /* nach der Stille kommt der Einsatz mit voller Kraft */
        float *zl = oL + off, *zr = oR + off;                   /* Drums (0–3) und FX (7) direkt, Bass und Musik in ihren Bus */
        if (ti == 4) { zl = busB[0]; zr = busB[1]; } else if (tr == 5 || tr == 6) { zl = busM[0]; zr = busM[1]; }
        for (int i = 0; i < n; i++) {
            vol += (vziel - vol) * 0.002f;                      /* Pegel gleitet (rund 10 ms) */
            float x = b[i] * (1.0f - sca * sc) * vol; sc *= sc_coef;
            float a = fabsf(x); if (a > pk) pk = a;
            zl[i] += x * pl; zr[i] += x * pr; sd[i] += x * ds; sr_[i] += x * rs; sx[i] += x * xs; sb[i] += x * bw;
            if (ti == 0) MS.kick[i] = a;
            { float q = x * x; en += q; e4 += q * q; }
        }
        if (ti < NT) { sp_energie[ti] += en; sp_aktiv[ti] += e4; } else if (ti == ZW) { zw_energie += en; zw_aktiv += e4; } else { ex_energie[ti - XW] += en; ex_aktiv[ti - XW] += e4; }
        t->vol_s = vol;
        t->peak = pk;
    }
    zu_still_vorher = zu_still;
    ms_busse(n, busB[0], busB[1], busM[0], busM[1], oL + off, oR + off);
    /* Breite (ab 1.39): was die Spuren je nach Rolle hineingeben (Hats, Percussion, Flächen, Effekte – Kick, Bass nie, Snare und
       Melodie kaum), kommt 11 ms später und durch einen Allpass verwischt NUR auf die Seite (links plus, rechts minus). Das macht
       breit, ohne dass sich in Mono etwas ändert: die Seite hebt sich dort genau auf. Unter 200 Hz bleibt alles in der Mitte. */
    if (E.brz && (MS.br[1] + MS.br[2] + MS.br[3] + MS.br[5] + MS.br[6] + MS.br[7] > 0.001f || E.br_hp != 0.0f)) {
        float hpk = 1.0f - expf(-2.0f * PI * 200.0f / sr), hp = E.br_hp;
        int vz = (int)(0.011f * sr); if (vz > E.brn - 1) vz = E.brn - 1;
        float *zl = oL + off, *zr = oR + off;
        for (int i = 0; i < n; i++) {
            hp += (sb[i] - hp) * hpk;
            E.brz[E.brw] = sb[i] - hp;
            int rp = E.brw - vz; if (rp < 0) rp += E.brn;
            if (++E.brw >= E.brn) E.brw = 0;
            float x = E.brz[rp], bo = E.brap[E.brapi], y = bo - 0.5f * x;
            E.brap[E.brapi] = x + 0.5f * y;
            if (++E.brapi >= E.brapn) E.brapi = 0;
            zl[i] += y; zr[i] -= y;
        }
        E.br_hp = fabsf(hp) < 1e-15f ? 0.0f : hp;
    }
    /* Pads – erst in einen eigenen Bus, dort die Stimm-Effekte, dann in den Mix */
    {
        static float bus[4096];
        int aktiv = 0;
        float ziel = pad_fx == PFX_TIEF ? exp2f(-(3 + 9 * pad_fx_st) / 12.0f) : pad_fx == PFX_HOCH ? exp2f((3 + 9 * pad_fx_st) / 12.0f) : 1.0f;
        { float a = n / (0.08f * sr); pad_tief_s += (ziel - pad_tief_s) * (a < 1.0f ? a : 1.0f); }     /* Tonhöhe gleitet (kein Knacks beim Drehen) */
        for (int v = 0; v < NPADV; v++) aktiv |= padv[v].on;
        if (aktiv && n <= 4096) {
            memset(bus, 0, sizeof(float) * n);
            for (int v = 0; v < NPADV; v++) if (padv[v].on) pad_stimme(&padv[v], bus, n);
            if (pad_fx == PFX_RADIO) {                                  /* Radio: 450–2800 Hz, etwas angezerrt */
                /* Radio/Telefon: nur das Band 450–2800 Hz (enger, je stärker), steil (je zwei Filter), mit Resonanz-Buckel und Zerre */
                float g1, k1, g2, k2, h, h2;
                float tief_hz = 380.0f + 320.0f * pad_fx_st, hoch_hz = 3400.0f - 1400.0f * pad_fx_st;
                svf_set(log2f(tief_hz / 30.0f) / 9.5f, 0.35f, &g1, &k1); svf_set(log2f(hoch_hz / 30.0f) / 9.5f, 0.45f, &g2, &k2);
                float dr = 2.0f + 6.0f * pad_fx_st;
                /* Lautheit angleichen: die Zerre bekommt immer gleich viel (egal wie laut der Satz liegt), danach wird um genau
                   so viel zurückgeregelt und das verlorene Band nachgehoben (je Stärke gemessen, werkzeug/lautheit_messen.py) –
                   so ist Radio etwa so laut wie ohne Effekt, statt bei leise eingepegelten Sätzen bis zu 8 dB lauter */
                const float a_e = 1.0f / (0.3f * sr);
                float aus_g = PAD_RADIO_LAUT * (1.0f + pad_fx_st * (PAD_RADIO_ST + PAD_RADIO_ST2 * pad_fx_st));
                for (int i = 0; i < n; i++) {
                    float x0 = bus[i];
                    pad_r_ein += (x0 * x0 - pad_r_ein) * a_e;
                    svf_lp(&pad_rf[0], x0, g1, k1, &h);                        /* Hochpass … */
                    svf_lp(&pad_rf[2], h, g1, k1, &h2);                        /* … zweimal */
                    float vor = 0.1f / sqrtf(pad_r_ein + 1e-8f); vor = vor > 20.0f ? 20.0f : vor < 0.25f ? 0.25f : vor;
                    pad_r_g += (vor - pad_r_g) * 0.002f;                       /* gleitet, damit die Regelung nicht selbst knackt */
                    float y = pad_weich(h2 * pad_r_g * dr) / (dr * pad_r_g);   /* angezerrt – die Obertöne der Zerre … */
                    y = svf_lp(&pad_rf[1], y, g2, k2, 0);                      /* … schneidet der Tiefpass gleich wieder weg (zweimal) */
                    bus[i] = aus_g * svf_lp(&pad_rf[3], y, g2, k2, 0);
                }
            }
            for (int i = 0; i < n; i++) {
                float x = bus[i];
                oL[off + i] += x; oR[off + i] += x; sd[i] += x * pad_ds; sr_[i] += x * pad_rs;
            }
        }
    }
    regie_klaenge(n, oL + off, oR + off, sd, sr_);
    textur_schicht(n, oL + off, oR + off, sr_);          /* die Textur-Schicht (ab 1.67): leise hinter allem */
    /* Eingang (Handpan, Mikrofon, anderes Instrument) */
    /* Mikro-Gain („in_vor“, −12 … +30 dB): gleich am Eingang, vor allem anderen (Autotune, Hall, Echo, Pegel „Eingang“).
       Für den Fall, dass vor dem Zynthian schon ein Regler sitzt und zu wenig ankommt. Die Spitze danach geht an die Anzeige
       (auch wenn der Eingang zugedreht ist); über 0,9 wird weich begrenzt, damit +30 dB nie hart verzerren oder knallen. */
    if (inL) {
        float vg = E.g[G_IN_VOR], vp = E.vorpeak;
        for (int i = 0; i < n; i++) {
            float a = fabsf(inL[off + i]) * vg, b2 = inR ? fabsf(inR[off + i]) * vg : a;
            if (a > vp) vp = a;
            if (b2 > vp) vp = b2;
        }
        E.vorpeak = vp;
    }
    if (inL && E.g[G_IN_GAIN] > 0.001f) {
        float ig = E.g[G_IN_GAIN], mon = E.g[G_IN_MON], idl = E.g[G_IN_DLY], irv = E.g[G_IN_REV]; float tune = E.g[G_IN_TUNE];
        float vg = E.g[G_IN_VOR];
        for (int i = 0; i < n; i++) {
            float el = inL[off + i], er = inR ? inR[off + i] : el;
            if (!(el > -64.0f && el < 64.0f)) el = 0;               /* NaN/unendlich von einem kaputten Gerät: nie in die Summe (sonst schweigt alles) */
            if (!(er > -64.0f && er < 64.0f)) er = 0;
            /* ab 1.37 auch nach dem Pegel „Eingang“ weich begrenzt: der Eingang kommt nie über 1,0 in die Summe und treibt
               den Begrenzer am Ausgang nicht – egal wie weit Gain und Lautstärke aufgedreht sind */
            float l = weich_grenze(weich_grenze(el * vg) * ig), r = weich_grenze(weich_grenze(er * vg) * ig), m = 0.5f * (l + r);
            if (tune > 0.001f) { m = at_schritt(m, tune); l = r = m; }     /* gestimmte Stimme: mono, auf beide Seiten */
            float a = fabsf(m); if (a > E.inpeak) E.inpeak = a;
            oL[off + i] += l * mon; oR[off + i] += r * mon; sd[i] += m * idl; sr_[i] += m * irv;
        }
    }
    /* Zweiter Effekt-Weg: Phaser, Flanger oder Bit-Brecher – was die Spuren hineinschicken, kommt verfremdet zurück */
    {
        int art = (int)E.g[G_FX2_ART]; float tiefe = clampf(E.g[G_FX2_TIEFE], 0, 1), xmix = E.g[G_FX2_MIX];
        double lfo_inc = 0.05 * pow(160.0, clampf(E.g[G_FX2_RATE], 0, 1)) / sr;
        for (int i = 0; i < n; i++) {
            float in = sx[i], y;
            if ((i & 15) == 0) {
                E.fx_ph += lfo_inc * 16; if (E.fx_ph >= 1) E.fx_ph -= 1;
                float lfo = 0.5f + 0.5f * sinf(2 * PI * (float)E.fx_ph);
                float w = tanf(PI * (250.0f + 3200.0f * lfo * (0.2f + 0.8f * tiefe)) / sr); E.fx_a = (w - 1) / (w + 1);
                E.fx_d = sr * (0.0008f + 0.006f * lfo * (0.15f + 0.85f * tiefe));
            }
            if (art == 0) {                                     /* Phaser: vier Allpässe im Kreis */
                float x = in + E.fx_fb * 0.6f;
                for (int s = 0; s < 4; s++) { float o = E.fx_a * x + E.ap_x[s] - E.fx_a * E.ap_y[s]; E.ap_x[s] = x; E.ap_y[s] = o; x = o; }
                E.fx_fb = x; y = 0.5f * (in + x);
            } else if (art == 1) {                              /* Flanger: kurze, schwankende Verzögerung mit Rückkopplung */
                float rp = E.flw - E.fx_d; if (rp < 0) rp += 2048;
                int i0 = (int)rp; float fr = rp - i0, d = E.fl[i0 & 2047] * (1 - fr) + E.fl[(i0 + 1) & 2047] * fr;
                E.fl[E.flw] = in + d * 0.65f; E.flw = (E.flw + 1) & 2047; y = 0.6f * (in + d);
            } else {                                            /* Bit-Brecher: weniger Abtastwerte, weniger Stufen */
                int halt = 1 + (int)(tiefe * 28); float stufen = powf(2.0f, 11.0f - 8.5f * tiefe);
                if (E.fx_n++ >= halt) { E.fx_n = 0; E.fx_halt = floorf(in * stufen + 0.5f) / stufen; }
                y = E.fx_halt;
            }
            if (!(y > -8.0f && y < 8.0f)) { y = 0; E.fx_fb = 0; memset(E.ap_x, 0, sizeof(E.ap_x)); memset(E.ap_y, 0, sizeof(E.ap_y)); }
            oL[off + i] += y * xmix; oR[off + i] += y * xmix;
        }
    }
    /* Delay (Ping-Pong, im Takt) */
    int dt = (int)(E.g[G_DLY_TIME] / E.inc); if (dt < 64) dt = 64; if (dt > E.dn - 1) dt = E.dn - 1;
    /* Bandecho (G_DLY_ART = 1, ab 1.35): jede Wiederholung läuft noch einmal über das „Band“ – Höhen und Tiefen gehen verloren
       (Tiefpass 3,4 kHz und 5,5 kHz hintereinander, Hochpass 170 Hz), das Band sättigt weich (auch eine hohe Rückkopplung schaukelt
       sich nur bis zu einem warmen Dröhnen auf), und der Bandlauf schwankt leicht (langsam ±0,25 %, schnell ±0,02 %): die Echos
       verstimmen sich ein paar Cent gegeneinander. Kostet je Wert zwei Sinus-Schritte (als Drehung gerechnet), sechs Filter-Schritte
       und zwei Divisionen – kein Speicher, keine Verzweigung in der Schleife außer der Art selbst. */
    int band = E.g[G_DLY_ART] > 0.5f;
    float be_a1 = 0, be_a2 = 0, be_ah = 0, be_c1 = 1, be_s1 = 0, be_c2 = 1, be_s2 = 0;
    if (band) {
        be_a1 = 1.0f - expf(-2.0f * PI * 3400.0f / sr); be_a2 = 1.0f - expf(-2.0f * PI * 5500.0f / sr); be_ah = 1.0f - expf(-2.0f * PI * 170.0f / sr);
        float w1 = 2.0f * PI * 0.55f / sr, w2 = 2.0f * PI * 6.1f / sr;
        be_c1 = cosf(w1); be_s1 = sinf(w1); be_c2 = cosf(w2); be_s2 = sinf(w2);
        if (BE.x1 * BE.x1 + BE.y1 * BE.y1 < 0.5f || BE.x1 * BE.x1 + BE.y1 * BE.y1 > 2.0f) { BE.x1 = 1; BE.y1 = 0; }
        if (BE.x2 * BE.x2 + BE.y2 * BE.y2 < 0.5f || BE.x2 * BE.x2 + BE.y2 * BE.y2 > 2.0f) { BE.x2 = 1; BE.y2 = 0; }
        { int dmax = (int)((float)E.dn * 0.99f) - 64; if (dt > dmax) dt = dmax; if (dt < 64) dt = 64; }   /* (Platz für die Schwankung des Bandlaufs) */
    }
    float fb = clampf(E.g[G_DLY_FB] + 0.25f * RV(NT, RV_DLY), 0, 0.93f), dmix = E.g[G_DLY_MIX], rmix = E.g[G_REV_MIX] * (1.0f + RV(NT, RV_REV));
    float room = 0.7f + 0.28f * clampf(E.g[G_REV_SIZE] + 0.6f * rk_hall, 0, 1), damp = 0.1f + 0.7f * clampf(E.g[G_REV_DAMP], 0, 1);
    float hf = 0.35f * rk_hall;                                /* Hall-Fahne: die ganze Mischung schwimmt in den Hall */
    /* Raum (ab 1.39): ein gemeinsamer Raum je Stil. Vor dem Hall ein Hochpass (kein Mulm im Rückweg – der Hall ist linear, vorn
       gefiltert klingt wie hinten gefiltert und braucht nur ein Filter statt zwei), eine Vorverzögerung (der Anschlag bleibt vorn,
       der Raum kommt danach) und zwei Allpässe (die Fahne wird dicht statt zu flattern). Der Rückweg duckt sich unter der Kick. */
    ms_raum_block();
    float r_an = MS.ist[MA_RAUM], r_duck = MS.ist[MA_RDUCK], r_hp = MS.ist[MA_RHP];
    float r_vz = MS.ist[MA_RVOR] * 0.001f * sr; if (r_vz > (float)(E.rvn - 2)) r_vz = (float)(E.rvn - 2); if (r_vz < 0) r_vz = 0;
    int r_vi = (int)r_vz; float r_vf = r_vz - (float)r_vi; double hall_e = 0;
    /* Master-Filter: unter 0,5 Tiefpass zu, über 0,5 Hochpass auf; Aufbau schiebt den Hochpass hoch */
    float lpc = 1.0f, hpc = 0.0f, g1 = 0, k1 = 1, g2 = 0, k2 = 1;
    float mdr = E.drive_s, mg = 1.0f + mdr * 5.0f, mvol = E.vol_s;
    float limrel = expf(-1.0f / (sr * 0.12f));
    float kl = clampf(E.g[G_KLEBER], 0, 1), kdc = 1.0f - expf(-1.0f / (sr * 0.03f));
    float katk = 1.0f - expf(-1.0f / (sr * 0.012f)), krel = 1.0f - expf(-1.0f / (sr * 0.2f)), kmk = 2.0f * kl, kmc = 1.0f - expf(-1.0f / (sr * 3.0f));
    float gsp = 1.0f - 2.0f * PI * 8.0f / sr;                 /* Gleichanteil-Sperre: Hochpass bei 8 Hz */
    for (int i = 0; i < n; i++) {
        if ((E.glatt = (E.glatt + 1) & 0xFFFF, (E.glatt & 15) == 1) || i == 0) {                  /* Master-Regler gleiten in 16-Sample-Schritten nach */
            E.fk_s += (E.g[G_FILTER] - E.fk_s) * 0.06f; E.drive_s += (E.g[G_DRIVE] - E.drive_s) * 0.06f;
            float fk = clampf(E.fk_s + RV(NT, RV_CUT), 0, 1);
            lpc = fk < 0.48f ? 0.25f + fk / 0.48f * 0.75f : 1.0f;
            hpc = fk > 0.52f ? (fk - 0.52f) / 0.48f * 0.8f : 0.0f; hpc += E.build * 0.55f; if (hpc > 0.85f) hpc = 0.85f;
            svf_set(lpc, E.g[G_FRES], &g1, &k1); svf_set(hpc, E.g[G_FRES], &g2, &k2);
            mdr = E.drive_s; mg = 1.0f + mdr * 5.0f;
        }
        mvol += (E.g[G_VOL] - mvol) * 0.002f;
        float dl, dR;
        if (band) {
            float nx = BE.x1 * be_c1 - BE.y1 * be_s1; BE.y1 = BE.x1 * be_s1 + BE.y1 * be_c1; BE.x1 = nx;      /* Bandlauf: zwei langsame Drehzeiger */
            nx = BE.x2 * be_c2 - BE.y2 * be_s2; BE.y2 = BE.x2 * be_s2 + BE.y2 * be_c2; BE.x2 = nx;
            float dtf = (float)dt * (1.0f + 0.0025f * BE.y1 + 0.0002f * BE.y2), rpf = (float)E.dw - dtf;
            if (rpf < 0) rpf += (float)E.dn;
            if (!(rpf >= 0)) rpf = 0;
            int r0 = (int)rpf; float fr = rpf - (float)r0; if (r0 >= E.dn) { r0 = E.dn - 1; fr = 0; }
            int r1 = r0 + 1; if (r1 >= E.dn) r1 = 0;
            float in[2] = { E.dl[r0] + (E.dl[r1] - E.dl[r0]) * fr, E.dr[r0] + (E.dr[r1] - E.dr[r0]) * fr }, out[2];
            for (int c = 0; c < 2; c++) {
                BE.lp[c] += (in[c] - BE.lp[c]) * be_a1; BE.lp2[c] += (BE.lp[c] - BE.lp2[c]) * be_a2;
                BE.hp[c] += (BE.lp2[c] - BE.hp[c]) * be_ah;
                float x = (BE.lp2[c] - BE.hp[c]) * 1.25f;                                          /* Bandsättigung (weich, ohne tanh) */
                if (x > 3.0f) x = 3.0f; else if (x < -3.0f) x = -3.0f;
                out[c] = x * (27.0f + x * x) / (27.0f + 9.0f * x * x) * 0.8f;
                if (!(out[c] > -4.0f && out[c] < 4.0f)) { out[c] = 0; BE.lp[c] = BE.lp2[c] = BE.hp[c] = 0; }
            }
            dl = out[0]; dR = out[1];
            E.dl[E.dw] = sd[i] + fb * dR; E.dr[E.dw] = fb * dl;
        } else {
            int rp = E.dw - dt; if (rp < 0) rp += E.dn;
            dl = E.dl[rp]; dR = E.dr[rp];
            E.dlp[0] += (dl - E.dlp[0]) * 0.45f; E.dlp[1] += (dR - E.dlp[1]) * 0.45f;
            E.dhp[0] += (E.dlp[0] - E.dhp[0]) * 0.02f; E.dhp[1] += (E.dlp[1] - E.dhp[1]) * 0.02f;
            E.dl[E.dw] = sd[i] + fb * (E.dlp[1] - E.dhp[1]); E.dr[E.dw] = fb * (E.dlp[0] - E.dhp[0]);
        }
        if (++E.dw >= E.dn) E.dw = 0;
        float rin = (sr_[i] + 0.3f * (dl + dR) * dmix + hf * (oL[off + i] + oR[off + i])) * 0.25f, rv[2];
        if (r_hp >= 20.0f) rin = bq(&MS.rhp, &MS.rhpz, rin);
        if (E.rvz) {
            E.rvz[E.rvw] = rin;
            int rp = E.rvw - r_vi; if (rp < 0) rp += E.rvn;
            int rq = rp - 1; if (rq < 0) rq += E.rvn;
            rin = E.rvz[rp] + (E.rvz[rq] - E.rvz[rp]) * r_vf;
            if (++E.rvw >= E.rvn) E.rvw = 0;
            for (int j = 0; j < 2; j++) {
                float bo = E.rdf[j][E.rdi[j]], y = bo - 0.6f * rin;
                E.rdf[j][E.rdi[j]] = rin + 0.6f * y;
                if (++E.rdi[j] >= E.rdn[j]) E.rdi[j] = 0;
                rin = y;
            }
        }
        for (int c = 0; c < 2; c++) {
            float acc = 0;
            for (int j = 0; j < 4; j++) {
                float y = E.comb[c][j][E.ci[c][j]];
                E.cst[c][j] = y * (1 - damp) + E.cst[c][j] * damp;
                E.comb[c][j][E.ci[c][j]] = rin + E.cst[c][j] * room;
                if (++E.ci[c][j] >= E.cn[c][j]) E.ci[c][j] = 0;
                acc += y;
            }
            for (int j = 0; j < 2; j++) {
                float bo = E.ap[c][j][E.ai[c][j]], y = bo - acc;
                E.ap[c][j][E.ai[c][j]] = acc + bo * 0.5f;
                if (++E.ai[c][j] >= E.an[c][j]) E.ai[c][j] = 0;
                acc = y;
            }
            rv[c] = acc;
        }
        { float rg = rmix * r_an * (1.0f - r_duck * MS.kduck[i]); rv[0] *= rg; rv[1] *= rg; hall_e += rv[0] * rv[0] + rv[1] * rv[1]; }
        float l = oL[off + i] + dl * dmix + rv[0], r = oR[off + i] + dR * dmix + rv[1];
        if (E.g[G_BUILD] > 0.5f) {                               /* Rauschen, das mit dem Aufbau anschwillt */
            E.noise_lp += (frand() - E.noise_lp) * (0.05f + 0.5f * E.build);
            float nz = (frand() - E.noise_lp) * E.build * E.build * 0.16f; l += nz; r += nz;
        }
        if (lpc < 0.999f) { l = svf_lp(&E.mf[0], l, g1, k1, 0); r = svf_lp(&E.mf[1], r, g1, k1, 0); }
        if (hpc > 0.001f) { float h; svf_lp(&E.bf[0], l, g2, k2, &h); l = h; svf_lp(&E.bf[1], r, g2, k2, &h); r = h; }
        if (mdr > 0.01f) { float nm = 1.0f / sqrtf(mg); l = sat(l * mg) * nm; r = sat(r * mg) * nm; }
        /* Stotter (Beat-Repeat) */
        E.st[0][E.stw] = l; E.st[1][E.stw] = r;
        if (E.st_on) {
            if (E.st_pos >= E.st_len) {
                int q = E.st_pos % E.st_len, ix = (E.st_start + q) % E.stn;
                float fd = 1.0f; int e = 96;
                if (q < e) fd = (float)q / e; else if (q > E.st_len - e) fd = (float)(E.st_len - q) / e;
                l = E.st[0][ix] * fd; r = E.st[1][ix] * fd;
            } else { E.st[0][(E.st_start + E.st_pos) % E.stn] = l; E.st[1][(E.st_start + E.st_pos) % E.stn] = r; }
            E.st_pos++;
        }
        if (BAND.an) {                                          /* Bandstopp: das eben Gespielte läuft langsamer und bleibt stehen */
            double x = BAND.t / (BAND.n > 1 ? BAND.n : 1);
            if (x >= 1.0) { BAND.an = 0; l = r = 0; }
            else {
                double v = x < 0.6 ? 1.0 - x / 0.6 * 0.85 : 0.15 * (1.0 - (x - 0.6) / 0.4);
                if (v < 0) v = 0;
                double rp = BAND.rp; while (rp < 0) rp += E.stn; while (rp >= E.stn) rp -= E.stn;
                int i0 = (int)rp, i1 = (i0 + 1) % E.stn; float fr = (float)(rp - i0);
                float g = (float)(x > 0.9 ? (1.0 - x) / 0.1 : 1.0);
                l = (E.st[0][i0] * (1 - fr) + E.st[0][i1] * fr) * g; r = (E.st[1][i0] * (1 - fr) + E.st[1][i1] * fr) * g;
                BAND.rp = rp + v; BAND.t += 1.0;
            }
        }
        if (++E.stw >= E.stn) E.stw = 0;
        if (E.metro > 0.001f) { E.metro_ph += E.metro_f / sr; float c = sinf(2 * PI * (float)E.metro_ph) * E.metro * 0.3f; l += c; r += c; E.metro *= 0.9985f; }
        /* Gesamt-Lautstärke: über dem Grundwert 0,8 wie bisher VOR Kleber/Begrenzer (lauter = dichter, nie übersteuert);
           darunter erst ganz am Ende (siehe unten) */
        { float vor = mvol > VOL_GRUND ? mvol : VOL_GRUND; l *= vor; r *= vor; }
        /* Gleichanteil sperren (Hochpass bei rund 8 Hz): unsymmetrische Wellen und Zerre schieben das Signal sonst aus der Mitte –
           das kostet Aussteuerung und knackt bei Start und Stop */
        { float yl = l - E.gx[0] + gsp * E.gy[0], yr = r - E.gx[1] + gsp * E.gy[1]; E.gx[0] = l; E.gx[1] = r; E.gy[0] = yl; E.gy[1] = yr; l = yl; r = yr; }
        float ms_l = l, ms_r = r;                                /* Eingang des Masterings */
        int alt_weg = !(MS.aktiv && MS.mix >= 1.0f && MS.ziel[MA_AN] >= 1.0f);   /* voll gemastert: Kleber und alter Begrenzer ruhen */
        if (kl > 0.001f && alt_weg) {
            /* Kleber: ein Bus-Kompressor, dessen Schwelle dem mittleren Pegel des Stücks folgt (3 dB darüber, gemittelt über rund
               3 Sekunden) – so arbeitet er in jedem Stil gleich: was über das Mittel hinausschießt, drückt er im Verhältnis 2,5 : 1 (bis
               6 dB × Kleber), der Rest kommt um 2 dB × Kleber lauter. Das Ganze rückt zusammen. Danach rundet ein weicher Begrenzer nur
               die obersten Spitzen (über 0,8) ab, bevor der Limiter sie überhaupt sehen muss */
            float lv = l * l > r * r ? l * l : r * r;
            E.kdet += (lv - E.kdet) * kdc;
            float db = 10.0f * lg10(E.kdet + 1e-12f);
            if (db > -60.0f) E.kmit += (db - E.kmit) * kmc;
            float ueber = db - (E.kmit + 3.0f);
            float soll = ueber > 0 ? ueber * (1.0f - 1.0f / 2.5f) : 0.0f; if (soll > 6.0f * kl) soll = 6.0f * kl;
            E.kgr += (soll - E.kgr) * (soll > E.kgr ? katk : krel);
            float gn = powf(10.0f, (kmk - E.kgr) / 20.0f);
            l *= gn; r *= gn;
            float al = fabsf(l), ar = fabsf(r);
            if (al > 0.8f) l = (l > 0 ? 1 : -1) * (0.8f + 0.2f * sat((al - 0.8f) / 0.2f));
            if (ar > 0.8f) r = (r > 0 ? 1 : -1) * (0.8f + 0.2f * sat((ar - 0.8f) / 0.2f));
        }
        if (alt_weg) {
            float a = fabsf(l) > fabsf(r) ? fabsf(l) : fabsf(r);
            float want = a > 0.89f ? 0.89f / a : 1.0f;
            if (want < E.lim) E.lim = want; else E.lim = 1.0f - (1.0f - E.lim) * limrel;
            l *= E.lim; r *= E.lim; if (E.lim < E.limmin) E.limmin = E.lim;
        }
        if (MS.aktiv) ms_wert(ms_l, ms_r, &l, &r);
        luecke(&l, &r);                                          /* Lückenfahne: nie ganz still, solange Musik läuft */
        /* Gesamt-Lautstärke als LETZTES: vorher saß sie vor Kleber und Mastering – deren Lautheits-Ausgleich (bis +24 dB) hob
           eine leise gedrehte Maschine wieder auf Ziel-Lautheit (Version 1.23: bei 4 % lauter als jedes andere Instrument) */
        { float nach = mvol < VOL_GRUND ? mvol / VOL_GRUND : 1.0f; l *= nach; r *= nach; }
        if (fabsf(l) > E.mpeak[0]) E.mpeak[0] = fabsf(l);
        if (fabsf(r) > E.mpeak[1]) E.mpeak[1] = fabsf(r);
        oL[off + i] = clampf(l, -1, 1); oR[off + i] = clampf(r, -1, 1);
    }
    E.vol_s = mvol;
    MS.hall_e += 0.5 * hall_e;
}

static void do_play(int on, uint32_t off) {
    if (on) {
        E.pos = 0; E.next_step = 0; E.next_tick = 0; E.base = 0; E.build = 0;
        if (E.g[G_CLOCK_SRC] > 0.5f) { E.ext_run = 1; E.ext_first = 1; E.playing = 0; }
        else { E.playing = 1; if (E.g[G_CLOCK_OUT] > 0.5f) { if (E.mo) mout(off, 1, 0xFA, 0, 0); else E.pm = 0xFA; } }
    } else {
        if (E.playing && E.g[G_CLOCK_SRC] < 0.5f && E.g[G_CLOCK_OUT] > 0.5f) { if (E.mo) mout(off, 1, 0xFC, 0, 0); else E.pm = 0xFC; }
        E.playing = 0; E.ext_run = 0;
        tm_regie_aus();
        for (int i = 0; i < NV; i++) release(i, off);
        for (int i = 0; i < NPEND; i++) E.pend[i].type = 0;
        if (LG.vor) lang_uebernehmen();
        if (E.queued >= 0) { E.cur = E.queued; E.queued = -1; }
    }
}

static void midi_in(const MEv *m) {
    int st = m->d[0];
    if (st >= 0xF8) {
        if (E.g[G_CLOCK_SRC] < 0.5f) return;
        uint64_t f = E.frame + m->off;
        if (st == 0xFA) { E.ext_takt = -1; E.ext_takt_da = 1; do_play(1, m->off); E.ext_warte = 0; }   /* (der nächste Clock-Schritt ist die Eins) */
        else if (st == 0xFB) { E.ext_run = 1; E.playing = 1; }
        else if (st == 0xFC) { E.ext_takt_da = 0; do_play(0, m->off); }
        else if (st == 0xF8) {
            if (E.ext_last) {
                double d = (double)(f - E.ext_last);
                if (d > E.sr * 60.0 / (320 * 24) && d < E.sr * 60.0 / (30 * 24))
                    E.ext_period = E.ext_period > 0 ? E.ext_period * 0.75 + d * 0.25 : d;
            }
            E.ext_last = f;
            E.ext_takt++;                                  /* Clock-Schritte seit dem Start von außen (96 je Takt) */
            if (E.ext_period > 0) E.ext_bpm = (float)(E.sr * 60.0 / (E.ext_period * 24));
            /* Play von Hand, während die fremde Clock schon läuft: erst am nächsten Taktanfang der Clock einsetzen
               (kennen wir ihren Start nicht, gleich beim nächsten Schritt) */
            if (E.ext_run && E.ext_period > 0 && !(E.ext_first && E.ext_warte && E.ext_takt_da && (E.ext_takt % 96) != 0)) {
                if (E.ext_first) { E.ext_first = 0; E.ext_warte = 0; E.ext_ticks = 0; E.pos = 0; E.next_step = 0; E.base = 0; E.playing = 1; }
                else E.ext_ticks++;
                double target = E.ext_ticks / 6.0, err = target - E.pos;
                if (fabs(err) > 1.0) { E.pos = target; E.next_step = (int64_t)ceil(target - 1e-9); err = 0; }
                E.inc = (1.0 / 6.0 + err) / E.ext_period;
                if (E.inc < 0) E.inc = 0;
            }
        }
        return;
    }
    int ch = (st & 0x0F) + 1, typ = st & 0xF0, want = (int)E.g[G_MIDI_CH], ti = (int)E.g[G_MIDI_TRACK];
    if (want > 0 && ch != want) return;
    if (ti < 0 || ti >= NT) return;
    if (typ == 0x90 && m->d[2] > 0) {
        trig(ti, m->d[1], m->d[2], E.t[ti].gate, m->off, 1);
        if (E.g[G_REC] > 0.5f && E.playing && E.nrec < 4) {
            Trk *t = &E.t[ti];
            int len = E.tlen[E.cur][ti] > 0 ? E.tlen[E.cur][ti] : E.plen[E.cur];
            int64_t k = (int64_t)floor(E.pos + 0.5) - E.base; if (k < 0) k = 0;
            float nt = t->p[P_TYPE] < 0.5f ? m->d[1] - 60 : m->d[1] - (E.g[G_ROOT] + E.g[G_TRANSPOSE] + 12 * t->p[P_OCT]);
            float *r = E.rec[E.nrec++]; r[0] = ti; r[1] = (float)(k % (len < 1 ? 16 : len)); r[2] = nt; r[3] = m->d[2];
        }
    } else if (typ == 0x80 || (typ == 0x90 && m->d[2] == 0)) {
        if (E.t[ti].p[P_TYPE] > 0.5f && fabsf(E.t[ti].lastmidi - E.t[ti].p[P_TUNE] - m->d[1]) < 0.5f) release(ti, m->off);
    }
}

/* ===================== Schnittstelle ===================== */
int tm_init(double sr) {
    memset(&E, 0, sizeof(E));
    memset(&AT, 0, sizeof(AT));
    E.fk_s = 0.5f; E.vol_s = 0.8f; E.mute_q = -1;
    E.sr = sr; E.rnd = 0x2545F491u; E.queued = -1; E.qart = 3; E.lim = 1.0f; E.limmin = 1.0f; E.kmit = -20.0f;
    E.dn = (int)(sr * 2.5); E.dl = calloc(E.dn, sizeof(float)); E.dr = calloc(E.dn, sizeof(float));
    E.stn = (int)(sr * 2.0); E.st[0] = calloc(E.stn, sizeof(float)); E.st[1] = calloc(E.stn, sizeof(float));
    static const int CB[4] = {1116, 1277, 1422, 1557}, AP[2] = {556, 341};
    for (int c = 0; c < 2; c++) {
        for (int j = 0; j < 4; j++) { E.cn[c][j] = (int)((CB[j] + c * 23) * sr / 44100.0); E.comb[c][j] = calloc(E.cn[c][j], sizeof(float)); }
        for (int j = 0; j < 2; j++) { E.an[c][j] = (int)((AP[j] + c * 23) * sr / 44100.0); E.ap[c][j] = calloc(E.an[c][j], sizeof(float)); }
    }
    /* Raum und Breite (ab 1.39): Vorverzögerung bis 125 ms, zwei Allpässe (3,4 und 4,8 ms), Breiten-Weg 16 ms + Allpass 3,7 ms.
       Fehlt dafür der Speicher, läuft der Kern ohne sie weiter (die Zeiger bleiben leer und werden überall geprüft). */
    E.rvn = (int)(sr * 0.125) + 4; E.rvz = calloc(E.rvn, sizeof(float));
    E.rdn[0] = (int)(149 * sr / 44100.0); E.rdn[1] = (int)(211 * sr / 44100.0);
    E.rdf[0] = calloc(E.rdn[0], sizeof(float)); E.rdf[1] = calloc(E.rdn[1], sizeof(float));
    if (!E.rvz || !E.rdf[0] || !E.rdf[1]) { free(E.rvz); free(E.rdf[0]); free(E.rdf[1]); E.rvz = 0; E.rdf[0] = E.rdf[1] = 0; }
    E.brn = (int)(sr * 0.016) + 4; E.brz = calloc(E.brn, sizeof(float)); E.brapn = (int)(163 * sr / 44100.0); E.brap = calloc(E.brapn, sizeof(float));
    if (!E.brz || !E.brap) { free(E.brz); free(E.brap); E.brz = 0; E.brap = 0; }
    /* Textur-Schicht (ab 1.67): drei Sekunden Mischung für die rückwärts laufenden Reste. Reicht der Speicher nicht,
       läuft die Schicht ohne Körner weiter (nur Rauschen durch die wandernden Resonanzen). */
    free(TX.ring);
    memset(&TX, 0, sizeof(TX));
    TX.rn = (int)(sr * TX_SEK) + 4; TX.ring = calloc(TX.rn, sizeof(float));
    if (!TX.ring) TX.rn = 0;
    TX.rnd = 0x7F4A7C15u; TX.lage[0] = 0.3f; TX.lage[1] = 0.5f; TX.lage[2] = 0.7f; TX.tief = 220.0f; TX.t_s = 220.0f;
    TX.farbe = 0.45f; TX.breite = 0.6f; TX.hall = 0.5f;
    if (!E.dl || !E.dr || !E.st[0] || !E.st[1]) return 0;
    for (int p = 0; p < NPAT; p++) E.plen[p] = 16;
    for (int i = 0; i < NV; i++) {
        Trk *t = &E.t[i]; t->p[P_VOL] = 0.8f; t->p[P_CUT] = 1.0f; t->p[P_DECAY] = 1.0f; t->p[P_SAMPLE] = -1; t->midinote = -1;
        t->p[P_REL] = 0.1f; t->p[P_FDECAY] = 0.3f; t->cut_s = 1.0f; t->vol_s = 0.8f;
    }
    E.g[G_BPM] = 170; E.g[G_VOL] = 0.8f; E.g[G_DLY_TIME] = 3; E.g[G_DLY_FB] = 0.45f; E.g[G_DLY_MIX] = 1.0f;
    E.g[G_REV_SIZE] = 0.6f; E.g[G_REV_MIX] = 1.0f; E.g[G_REV_DAMP] = 0.4f; E.g[G_FILTER] = 0.5f; E.g[G_FRES] = 0.25f;
    E.g[G_FX2_RATE] = 0.35f; E.g[G_FX2_TIEFE] = 0.6f; E.g[G_FX2_MIX] = 1.0f; E.g[G_FOLGE_STEPS] = 16;
    E.g[G_SC_TIME] = 0.3f; E.g[G_ROOT] = 36; E.g[G_MIDI_TRACK] = 5; E.g[G_IN_MON] = 1; E.g[G_NOTES_OUT] = 1; E.g[G_IN_VOR] = 1;
    E.inc = 170.0 / 60.0 * 4.0 / sr;
    regie_leeren();
    ms_init(sr);
    /* auch alles, was außerhalb von E steht, beginnt frisch (ab 1.39): ein zweiter Kern im selben Prozess (Werkzeuge, Tests) klingt
       sonst je nach Vorgeschichte anders – gleiche Saat soll Wert für Wert denselben Ton geben */
    LF.sr = 0; BE.x1 = 1; BE.y1 = 0; BE.x2 = 1; BE.y2 = 0; BE.lp[0] = BE.lp[1] = BE.lp2[0] = BE.lp2[1] = BE.hp[0] = BE.hp[1] = 0;
    memset(padv, 0, sizeof(padv)); memset(padq, 0, sizeof(padq)); memset(pad_rf, 0, sizeof(pad_rf));
    pad_fx = 0; pad_fx_st = 0.5f; pad_tief_s = 1.0f; pad_r_ein = 1e-6f; pad_r_g = 1.0f; pad_radio_naechst = 1.0f;
    zu_still = zu_still_vorher = 0;
    for (int i = 0; i <= NT; i++) sp_energie[i] = sp_aktiv[i] = 0;
    memset(&LG, 0, sizeof(LG)); memset(&ZS, 0, sizeof(ZS)); ZS.quelle = 5; ZS.gain = 0.5f; ZS.welle = -1; ZS.slot = -1; ZS.vol = 1.0f; zw_energie = zw_aktiv = 0;
    tm_fx_aus(); memset(FXV, 0, sizeof(FXV));
    memset(&EX, 0, sizeof(EX)); for (int i = 0; i < NX; i++) { EX.leit[i] = 5; ex_energie[i] = ex_aktiv[i] = 0; }
    return NT;
}
void tm_set_g(int id, float v) {
    if (id < 0 || id >= NG || !(v > -1e9f && v < 1e9f)) return;
    {
        float a = 0, b = 1;
        switch (id) {
            case G_BPM: a = 30; b = 300; break; case G_SWING: b = 0.4f; break; case G_VOL: b = 1.5f; break; case G_DLY_TIME: a = 0.25f; b = 16; break;
            case G_DLY_FB: b = 0.93f; break; case G_DLY_MIX: case G_REV_MIX: case G_FX2_MIX: b = 2; break; case G_IN_GAIN: b = 8; break;
            case G_STUTTER: b = 16; break; case G_BREAKMASK: case G_SOLOMASK: b = 255; break; case G_ROOT: b = 96; break; case G_MIDI_TRACK: a = -1; b = NT - 1; break;
            case G_MIDI_CH: b = 16; break; case G_TRANSPOSE: a = -24; b = 24; break; case G_SCALE: b = 4095; break; case G_FOLGE_N: b = 8; break;
            case G_FOLGE_STEPS: b = 256; break; case G_KICKSUB: case G_KLEBER: case G_LEBEN: case G_IN_TUNE: a = 0; b = 1; break; case G_IN_VOR: a = 0; b = 40; break; case G_FX2_ART: b = 2; break; default: if (id >= G_F0) { a = -24; b = 24; } break;
        }
        v = clampf(v, a, b);
    }
    if (id == G_STUTTER) {
        if (v > 0.01f && !E.st_on) { E.st_len = (int)(v / E.inc); if (E.st_len < 256) E.st_len = 256; if (E.st_len > E.stn - 1) E.st_len = E.stn - 1; E.st_pos = 0; E.st_start = E.stw; E.st_on = 1; }
        else if (v <= 0.01f) E.st_on = 0;
    }
    if (id == G_BUILD && v < 0.5f) E.build = 0;
    E.g[id] = v;
}
float tm_get_g(int id) { return (id >= 0 && id < NG) ? E.g[id] : 0; }
void tm_set_p(int t, int id, float v) {
    if (t < 0 || t == ZW || t >= NV || id < 0 || id >= NP || !(v > -1e9f && v < 1e9f)) return;       /* auch NaN bleibt draußen */
    float a = 0, b = 1;
    switch (id) {
        case P_VOL: b = 2; break; case P_PAN: a = -1; break; case P_TUNE: a = -48; b = 48; break; case P_OCT: a = -4; b = 4; break;
        case P_WAVE: b = 3; break; case P_CHORD: b = 7; break; case P_MIDICH: b = 16; break; case P_SAMPLE: a = -1; b = NSAMP - 1; break;
        case P_KEYREF: b = 11; break; case P_FOLGT: b = 3; break; case P_GRUND: b = 127; break; case P_TIEF: b = 400; break; case P_WOB: b = 7; break; default: break;
    }
    E.t[t].p[id] = clampf(v, a, b);
    if (t >= XW && id == P_VOL && !E.t[t].active && !E.t[t].sv[0].on && !E.t[t].sv[1].on) E.t[t].vol_s = E.t[t].p[P_VOL];   /* eine schweigende Extra-Spur gleitet nicht: sie setzt mit ihrem Pegel ein */
    if (id == P_SAMPLE) E.t[t].nlage = 0;                    /* neuer Klang: seine Lagen kommen gleich hinterher (oder gar nicht) */
}
void tm_set_steps(int p, int t, const Step *s) { if (p >= 0 && p < NPAT && t >= 0 && t < NT) memcpy(E.pat[p][t], s, sizeof(Step) * NSTEP); }
void tm_set_len(int p, int len) { if (p >= 0 && p < NPAT && len > 0 && len <= NSTEP) E.plen[p] = len; }
void tm_set_tlen(int p, int t, int len) { if (p >= 0 && p < NPAT && t >= 0 && t < NT && len >= 0 && len <= NSTEP) E.tlen[p][t] = len; }
void tm_set_sample(int slot, const float *d, int n) {
    if (slot < 0 || slot >= NSAMP) return;
    for (int i = 0; i < NV; i++) for (int v = 0; v < 2; v++) if (E.t[i].sv[v].slot == slot) E.t[i].sv[v].on = 0;   /* (auch zweite Stimme und Extra-Spuren) */
    E.mip[slot][0] = E.mip[slot][1] = 0; E.mlen[slot][0] = E.mlen[slot][1] = 0;     /* die gefilterten Fassungen kommen gleich danach */
    E.smp[slot] = d; E.slen[slot] = n;
}
/* Gefilterte Fassung eines Klangs mit halber (stufe 0) oder viertel (stufe 1) Abtastrate – für hoch gestimmte Töne.
   Wie beim Klang selbst gehört der Speicher dem Aufrufer (Python bzw. die App) und muss liegen bleiben, solange er gesetzt ist. */
void tm_set_mip(int slot, int stufe, const float *d, int n) {
    if (slot < 0 || slot >= NSAMP || stufe < 0 || stufe > 1) return;
    E.mip[slot][stufe] = (d && n > 2) ? d : 0; E.mlen[slot][stufe] = (d && n > 2) ? n : 0;
}
/* Lagen einer Spur setzen (n = 0: keine). basis = um wie viele Halbtöne die Aufnahme höher klingt als der Haupt-Klang der Spur. */
void tm_set_lagen(int t, int n, const int *slots, const float *basis, const float *gain) {
    if (t < 0 || t == ZW || t >= NV) return;
    Trk *k = &E.t[t];
    k->nlage = 0;
    if (n <= 0 || !slots || !basis) return;
    if (n > NLAGE) n = NLAGE;
    int m = 0;
    for (int i = 0; i < n; i++) {
        if (slots[i] < 0 || slots[i] >= NSAMP || !(basis[i] > -60.0f && basis[i] < 60.0f)) continue;
        float g = gain ? gain[i] : 1.0f;
        k->lslot[m] = slots[i]; k->lbasis[m] = basis[i]; k->lgain[m] = (g > 0.25f && g < 4.0f) ? g : 1.0f; m++;
    }
    k->nlage = m;
}
void tm_play(int on) { do_play(on, 0); E.ext_warte = on && E.g[G_CLOCK_SRC] > 0.5f; }   /* Play von Hand: bei fremder Clock auf deren Taktanfang warten */
/* Stumm-Szene: Bit i = Spur i stumm. Läuft die Maschine, gilt sie ab dem nächsten Takt – sonst sofort. */
void tm_szene(int maske) {
    if (E.playing) { E.mute_q = maske & 255; return; }
    for (int i = 0; i < NT; i++) E.t[i].p[P_MUTE] = (maske >> i & 1) ? 1.0f : 0.0f;
    E.mute_q = -1;
}
/* Muster vormerken. art: 0 sofort · 1 nächster Schlag · 2 nächster Takt · 3 Ende des Musters (wie bisher, siehe fire_step).
   Steht die Maschine, gilt das Muster sofort. */
void tm_queue_art(int p, int art) {
    if (p < 0 || p >= NPAT) return;
    E.qart = art < 0 ? 3 : (art > 3 ? 3 : art);
    if (E.playing && p != E.cur) E.queued = p; else if (E.playing) E.queued = -1; else { E.cur = p; E.queued = -1; }
}
void tm_queue(int p) { tm_queue_art(p, 3); }
void tm_trigger(int t, int note, int vel) { if (t >= 0 && t < NT) trig(t, note, vel, 0, 0, 0); }
void tm_release(int t) { if (t >= 0 && t < NT) release(t, 0); }

/* Alles zurücksetzen, was einen kaputten Wert weitertragen könnte (Filter, Delay, Hall, Effekte, Stimmen). */
static void heilen(void) {
    memset(E.dl, 0, E.dn * sizeof(float)); memset(E.dr, 0, E.dn * sizeof(float));
    memset(E.st[0], 0, E.stn * sizeof(float)); memset(E.st[1], 0, E.stn * sizeof(float));
    for (int c = 0; c < 2; c++) {
        for (int j = 0; j < 4; j++) { memset(E.comb[c][j], 0, E.cn[c][j] * sizeof(float)); E.cst[c][j] = 0; }
        for (int j = 0; j < 2; j++) memset(E.ap[c][j], 0, E.an[c][j] * sizeof(float));
        E.mf[c].ic1 = E.mf[c].ic2 = E.bf[c].ic1 = E.bf[c].ic2 = 0; E.dlp[c] = E.dhp[c] = 0;
    }
    memset(E.fl, 0, sizeof(E.fl)); memset(E.ap_x, 0, sizeof(E.ap_x)); memset(E.ap_y, 0, sizeof(E.ap_y));
    if (E.rvz) { memset(E.rvz, 0, E.rvn * sizeof(float)); memset(E.rdf[0], 0, E.rdn[0] * sizeof(float)); memset(E.rdf[1], 0, E.rdn[1] * sizeof(float)); }
    if (E.brz) { memset(E.brz, 0, E.brn * sizeof(float)); memset(E.brap, 0, E.brapn * sizeof(float)); }
    E.br_hp = 0;
    E.gx[0] = E.gx[1] = E.gy[0] = E.gy[1] = 0;
    memset(padv, 0, sizeof(padv)); memset(padq, 0, sizeof(padq)); pad_fx = 0; pad_fx_st = 0.5f; pad_tief_s = 1.0f; memset(pad_rf, 0, sizeof(pad_rf)); pad_r_ein = 1e-6f; pad_r_g = 1.0f;
    E.fx_fb = E.fx_halt = 0; E.ks_on = 0; E.kgr = 0; E.kdet = 0; E.kmit = -20.0f; E.lim = 1; E.sc = 0; E.metro = 0; E.noise_lp = 0; E.fk_s = 0.5f; E.vol_s = E.g[G_VOL]; E.drive_s = 0; E.build = 0;
    for (int i = 0; i < NV; i++) {
        Trk *t = &E.t[i]; t->f.ic1 = t->f.ic2 = 0; t->active = 0; t->gate = 0; t->aenv = t->fenv = 0; t->sv[0].on = t->sv[1].on = 0;
        t->cut_s = t->p[P_CUT]; t->vol_s = t->p[P_VOL]; t->freq = t->ftarget = 110; t->peak = 0;
        t->hf.ic1 = t->hf.ic2 = 0;
    }
    memset(&AT, 0, sizeof(AT));
    /* Textur-Schicht: Filter und Körner zurück auf null, der Ring leer – die Zeiger und die Einstellungen bleiben */
    if (TX.ring) memset(TX.ring, 0, TX.rn * sizeof(float));
    memset(TX.f, 0, sizeof(TX.f)); TX.hp[0] = TX.hp[1] = TX.lp[0] = TX.lp[1] = 0;
    TX.v_s = 0; TX.rw = 0; TX.rzu = 0; TX.rpause = 0; TX.an = 0;
    ms_leeren();
    regie_leeren();
    E.geheilt++;
}

/* Der Ausgang ist immer auf ±1 begrenzt – ein aufgeschaukelter Zustand im Inneren (Filter bei 1e20, ein NaN im Pegelmesser)
   fiele dort nicht auf, klänge aber als Dauer-Knacken oder Stille und bliebe bis zum Neustart. Darum je Block ein Blick auf
   die Zustände der Summe (ein paar Vergleiche): gesund liegen sie weit unter 100. */
static inline int ok_(float x, float g) { return x > -g && x < g; }
static int innen_kaputt(void) {
    for (int c = 0; c < 2; c++) {
        if (!ok_(E.mf[c].ic1, 1e6f) || !ok_(E.mf[c].ic2, 1e6f) || !ok_(E.bf[c].ic1, 1e6f) || !ok_(E.bf[c].ic2, 1e6f)) return 1;
        if (!ok_(E.gx[c], 1e6f) || !ok_(E.gy[c], 1e6f) || !ok_(E.dlp[c], 1e6f) || !ok_(E.dhp[c], 1e6f)) return 1;
        for (int j = 0; j < 4; j++) if (!ok_(E.cst[c][j], 1e6f)) return 1;
    }
    if (!ok_(E.br_hp, 1e6f) || !ok_(MS.rhpz.z1, 1e6f) || !ok_(MS.rhpz.z2, 1e6f)) return 1;
    /* Dazu (ab 1.51) die Zustände, die eine Spur still stellen können, ohne dass am Ausgang ein NaN ankäme: der gleitende
       Pegel und der gleitende Filter je Spur, die Spur-Filter selbst, und die Verstärkung der Lautheits-Regelung samt
       Begrenzer-Hüllkurve. Ein NaN darin bliebe NaN – und NaN mal irgendetwas ist Stille, nicht Krach. */
    for (int i = 0; i < NV; i++) {
        const Trk *t = &E.t[i];
        if (!ok_(t->vol_s, 1e6f) || !ok_(t->cut_s, 1e6f) || !ok_(t->f.ic1, 1e6f) || !ok_(t->f.ic2, 1e6f) || !ok_(t->hf.ic1, 1e6f) || !ok_(t->hf.ic2, 1e6f)) return 1;
    }
    if (!ok_(MS.g_lin, 1e6f) || !ok_(MS.g_db, 300.0f) || !ok_(MS.lenv, 1e6f) || !ok_(MS.korr, 300.0f) || !ok_(E.vol_s, 1e6f) || !ok_(E.fk_s, 1e6f)) return 1;
    return !ok_(E.kdet, 1e12f) || !ok_(E.kmit, 300.0f) || !ok_(E.kgr, 300.0f) || !ok_(AT.lp, 1e6f) || !ok_(AT.halbton, 1e3f);
}
/* Von außen heilen (ab 1.51): die Ton-Maschine ruft das, wenn der Ausgang still bleibt, obwohl etwas klingen müsste –
   lieber ein Block Stille und alles frisch als ein Abriss, der bis zum Neustart bleibt. */
void tm_heilen(void) { heilen(); }

static void verarbeiten(int n, const float *inL, const float *inR, float *oL, float *oR, const MEv *mi, int nmi, MEv *mo, int *nmo, int maxmo) {
    E.mo = mo; E.nmo = *nmo; E.maxmo = maxmo;
    if (E.pm) { mout(0, 1, E.pm, 0, 0); E.pm = 0; }
    int done = 0, im = 0;
    while (done < n) {
        while (im < nmi && (int)mi[im].off <= done) midi_in(&mi[im++]);
        if (E.g[G_CLOCK_SRC] < 0.5f) E.inc = clampf(E.g[G_BPM], 30, 300) / 60.0 * 4.0 / E.sr;
        /* fällige Ereignisse */
        for (int i = 0; i < NPEND; i++) {
            Pend *p = &E.pend[i];
            if (!p->type || p->at > E.frame + done) continue;
            if (p->type == 1) trig(p->track, p->note, p->vel, (p->flags & 2) != 0, done, 0);
            else if (p->type == 2 && (E.t[p->track].p[P_TYPE] < 0.5f || E.t[p->track].serial == p->serial)) release(p->track, done);
            p->type = 0;
        }
        int c = n - done; if (c > CH) c = CH;
        if (im < nmi && (int)mi[im].off - done < c) c = mi[im].off - done;
        for (int i = 0; i < NPEND; i++) if (E.pend[i].type) { int64_t d = (int64_t)(E.pend[i].at - E.frame) - done; if (d > 0 && d < c) c = (int)d; }
        if (E.playing && E.inc > 0) {
            double sw = clampf(E.g[G_SWING], 0, 0.4f);
            for (;;) {
                double tp = (double)E.next_step + ((E.next_step - E.base) & 1 ? sw : 0.0);
                double tk = E.next_tick / 6.0;
                if (E.pos >= tk - 1e-9 && E.g[G_CLOCK_SRC] < 0.5f) { if (E.g[G_CLOCK_OUT] > 0.5f) mout(done, 1, 0xF8, 0, 0); E.next_tick++; continue; }
                if (E.pos >= tp - 1e-9) { pad_faellig(E.next_step); fire_step(E.next_step, done); E.next_step++; continue; }
                double nx = tp; if (E.g[G_CLOCK_SRC] < 0.5f && tk < nx) nx = tk;
                int64_t d = (int64_t)ceil((nx - E.pos) / E.inc); if (d < 1) d = 1;
                if (d < c) c = (int)d;
                break;
            }
            if (E.g[G_BUILD] > 0.5f) { E.build += (float)(c * E.inc / 64.0); if (E.build > 1) E.build = 1; }
        }
        if (c < 1) c = 1;
        render(c, done, inL, inR, oL, oR);
        if (E.playing) E.pos += E.inc * c;
        done += c;
    }
    while (im < nmi) midi_in(&mi[im++]);
    E.frame += n; *nmo = E.nmo; E.mo = 0;
}

void tm_process(int n, const float *inL, const float *inR, float *oL, float *oR, const MEv *mi, int nmi, MEv *mo, int *nmo, int maxmo) {
    /* winzige Zahlen (Ausklang von Hall und Delay) sofort zu null machen – sie kosten sonst unnötig Rechenzeit */
#if defined(__aarch64__)
    uint64_t fpcr; __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr)); __asm__ volatile("msr fpcr, %0" : : "r"(fpcr | (1ull << 24)));
#endif
    verarbeiten(n, inL, inR, oL, oR, mi, nmi, mo, nmo, maxmo);
    int kaputt = 0;
    for (int i = 0; i < n; i++) if (!(oL[i] >= -1.0f && oL[i] <= 1.0f) || !(oR[i] >= -1.0f && oR[i] <= 1.0f)) { kaputt = 1; break; }
    if (!kaputt && innen_kaputt()) kaputt = 1;
    if (kaputt) {                                               /* darf nie passieren – falls doch: einen Block Stille, alles frisch, weiter */
        memset(oL, 0, n * sizeof(float)); memset(oR, 0, n * sizeof(float));
        heilen();
    }
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr, %0" : : "r"(fpcr));
#endif
}

/* Zustand für die Oberfläche: 64 Fließkommazahlen (Spitzen werden beim Lesen zurückgesetzt) */
void tm_state(float *o) {
    memset(o, 0, 64 * sizeof(float));
    int len = E.plen[E.cur] > 0 ? E.plen[E.cur] : 16;
    int64_t k = E.next_step - 1 - E.base; if (k < 0) k = 0;
    o[0] = E.playing; o[1] = (float)(k % len); o[2] = E.cur; o[3] = E.queued;
    o[4] = E.g[G_CLOCK_SRC] > 0.5f ? E.ext_bpm : E.g[G_BPM];
    for (int i = 0; i < NT; i++) {
        o[5 + i] = E.t[i].peak; E.t[i].peak = 0;
        int tl = E.tlen[E.cur][i] > 0 ? E.tlen[E.cur][i] : len; o[52 + i] = (float)(k % tl);
    }
    o[13] = E.mpeak[0]; o[14] = E.mpeak[1]; o[15] = E.inpeak; E.mpeak[0] = E.mpeak[1] = E.inpeak = 0;
    o[16] = E.trigmask; E.trigmask = 0;
    o[17] = (E.ext_last && E.frame - E.ext_last < (uint64_t)E.sr) ? 1 : 0;
    o[18] = (float)(k / 16); o[19] = E.nrec; o[60] = E.build; o[61] = E.limmin; E.limmin = 1.0f; o[62] = E.ext_run;
    for (int i = 0; i < E.nrec; i++) memcpy(&o[20 + 4 * i], E.rec[i], 4 * sizeof(float));
    o[41] = E.vorpeak; E.vorpeak = 0;
    /* Mastering: Lautheit (LUFS, 3 s), Kleber, Begrenzer (größte Absenkung seit dem letzten Lesen), Spitze (dBFS), Anteil, Stufe,
       Verstärkung der Lautheits-Regelung, größte Band-Absenkung – dazu (55, 56) Nachregelung und lange Eingangs-Lautheit */
    o[42] = MS.aktiv ? MS.lufs_st : -70.0f; o[43] = MS.kl_gr; o[44] = MS.l_gr_max; o[45] = zu_db(MS.spitze); o[46] = MS.mix; o[47] = MS.stufe;
    o[48] = MS.g_db; o[49] = MS.bgr[0] > MS.bgr[1] ? (MS.bgr[0] > MS.bgr[2] ? MS.bgr[0] : MS.bgr[2]) : (MS.bgr[1] > MS.bgr[2] ? MS.bgr[1] : MS.bgr[2]);
    o[55] = MS.korr; o[56] = MS.lein_lang;   /* Lautheits-Regelung (ab 1.49, für die Fehlersuche): Nachregelung, lange Eingangs-Lautheit */
    MS.l_gr_max = 0; MS.spitze = 0;
    { int ra = ZU.an ? 1 : 0; for (int i = 0; i < NRK; i++) if (RK[i].an) ra |= RK[i].an == 2 ? 2 : 4; if (BAND.an) ra |= 8; o[50] = (float)ra; }
    { int bl = LG.len[E.cur][0]; o[51] = bl > 0 ? (float)((k % bl) / 16 + 1) + 0.001f * (float)(bl / 16) : 0.0f; }   /* Bogen: Takt (ab 1) + Länge/1000 */
    o[36] = E.seg; o[38] = E.shift; o[39] = E.mute_q; o[40] = E.geheilt;
    { int mm = 0; for (int i = 0; i < NT; i++) if (E.t[i].p[P_MUTE] > 0.5f) mm |= 1 << i; o[37] = mm; }
    E.nrec = 0;
}
