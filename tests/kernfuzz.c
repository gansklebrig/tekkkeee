// Härtetest für den Klang-Kern: zufällige Regler, Muster, Befehle und MIDI – mit Speicher- und Rechen-Prüfung (ASan/UBSan)
#include "../engine.c"
#include <stdio.h>
static uint32_t z = 12345;
static uint32_t rnd(void) { z ^= z << 13; z ^= z >> 17; z ^= z << 5; return z; }
static float rf(float a, float b) { return a + (b - a) * (rnd() % 100000) / 100000.0f; }
int main(int argc, char **argv) {
    z = argc > 1 ? atoi(argv[1]) : 1;
    long runden = argc > 2 ? atol(argv[2]) : 20000;
    tm_init(48000);
    static float smp[40][30000];
    for (int s = 0; s < 40; s++) { int n = 200 + rnd() % 29000; for (int i = 0; i < n; i++) smp[s][i] = rf(-1, 1) * expf(-i / 4000.0f); tm_set_sample(s, smp[s], n - 1); }
    static float inL[4096], inR[4096], oL[4096], oR[4096];
    MEv mi[64], mo[256];
    tm_play(1);
    if (z & 1) tm_master(MA_AN, 1);                   /* jede zweite Saat mit Mastering */
    int echt = argc > 3;                              /* nur Werte, wie sie die Oberfläche wirklich schickt */
    for (long r = 0; r < runden; r++) {
        int was = rnd() % 14;
        if (echt) {
            if (was < 5) {
                int g = rnd() % NG; float v = rf(0, 1);
                if (g == G_BPM) v = rf(60, 240); else if (g == G_DLY_TIME) v = (float[]){1, 1.5f, 2, 3, 4, 6, 8}[rnd() % 7]; else if (g == G_TRANSPOSE) v = (int)rf(-12, 12);
                else if (g == G_ROOT) v = 36 + rnd() % 12; else if (g == G_STUTTER) v = (float[]){0, 0, 0.5f, 1, 2, 3, 4}[rnd() % 7]; else if (g == G_SWING) v = rf(0, 0.34f);
                else if (g == G_VOL) v = rf(0, 1.2f); else if (g == G_DLY_MIX || g == G_REV_MIX || g == G_FX2_MIX) v = rf(0, 1.5f); else if (g == G_IN_GAIN) v = rf(0, 4);
                else if (g == G_FX2_ART) v = rnd() % 3; else if (g == G_FOLGE_N) v = 1 + rnd() % 8; else if (g == G_FOLGE_STEPS) v = 8 << (rnd() % 4);
                else if (g >= G_F0) v = (int)rf(-12, 12); else if (g == G_SCALE) v = 1453; else if (g == G_BREAKMASK || g == G_SOLOMASK) v = rnd() % 256;
                else if (g == G_MIDI_TRACK) v = rnd() % 8; else if (g == G_MIDI_CH) v = rnd() % 17;
                else if (g == G_CLOCK_SRC || g == G_CLOCK_OUT || g == G_FILL || g == G_BUILD || g == G_METRO || g == G_REC || g == G_IN_MON || g == G_NOTES_OUT) v = rnd() % 2;
                tm_set_g(g, v);
            } else if (was < 10) {
                int k = rnd() % NP; float v = rf(0, 1);
                if (k == P_VOL) v = rf(0, 1.5f); else if (k == P_PAN) v = rf(-1, 1); else if (k == P_TUNE) v = (int)rf(-24, 24); else if (k == P_OCT) v = (int)rf(-2, 3);
                else if (k == P_WAVE) v = rnd() % 3; else if (k == P_CHORD) v = rnd() % 8; else if (k == P_SAMPLE) v = rnd() % 40; else if (k == P_MIDICH) v = rnd() % 17;
                else if (k == P_TYPE || k == P_MUTE || k == P_FOLGT) v = rnd() % 2; else if (k == P_KEYREF) v = rnd() % 12; else if (k == P_RES) v = rf(0, 0.97f);
                tm_set_p(rnd() % NT, k, v);
            } else if (was == 10) { Step st[NSTEP]; for (int i = 0; i < NSTEP; i++) { st[i].flags = (rnd() % 3 == 0) | (rnd() % 5 == 0) << 1; st[i].vel = 1 + rnd() % 127; st[i].note = (int)rf(-36, 48); st[i].len = 1 + rnd() % 16; st[i].prob = 10 + rnd() % 91; st[i].ratch = 1 + rnd() % 4; st[i].mt = (int)rf(-50, 50); } tm_set_steps(rnd() % NPAT, rnd() % NT, st); }
            else if (was == 11) { if (rnd() % 2) tm_queue(rnd() % NPAT); else tm_queue_art(rnd() % NPAT, (int)(rnd() % 7) - 2); }
            else if (was == 12) tm_trigger(rnd() % NT, (int)rf(-36, 48), 1 + rnd() % 127);
            else if (rnd() % 30 == 0) tm_play(rnd() % 2);
            was = 99;
        }
        if (was == 0) tm_set_g(rnd() % (NG + 2) - 1, (rnd() % 5 == 0) ? rf(-1e4, 1e4) : rf(-0.5, 2.5));
        else if (was == 1) tm_set_p(rnd() % (NT + 2) - 1, rnd() % (NP + 2) - 1, (rnd() % 6 == 0) ? rf(-1e4, 1e4) : rf(-0.5, 2.0));
        else if (was == 2) { Step st[NSTEP]; for (int i = 0; i < NSTEP; i++) { st[i].flags = rnd() % 4; st[i].vel = rnd(); st[i].note = rnd(); st[i].len = rnd(); st[i].prob = rnd() % 130; st[i].ratch = rnd() % 7; st[i].mt = rnd(); } tm_set_steps(rnd() % (NPAT + 1), rnd() % (NT + 1), st); }
        else if (was == 3) { tm_set_len(rnd() % NPAT, rnd() % 70); tm_set_tlen(rnd() % NPAT, rnd() % NT, rnd() % 70); }
        else if (was == 4) { if (rnd() % 2) tm_queue(rnd() % (NPAT + 2) - 1); else tm_queue_art(rnd() % (NPAT + 2) - 1, (int)(rnd() % 9) - 3); }
        else if (was == 5) tm_trigger(rnd() % (NT + 2) - 1, (int)rf(-300, 300), rnd() % 300);
        else if (was == 6) tm_release(rnd() % (NT + 2) - 1);
        else if (was == 7 && rnd() % 6 == 0) {                 /* Lagen: auch mit Unsinn (falsche Plätze, wilde Abstände, zu viele) */
            int sl[12]; float ba[12], ga[12]; int n = (int)(rnd() % 14) - 2;
            for (int i = 0; i < 12; i++) { sl[i] = (int)(rnd() % 60) - 10; ba[i] = rf(-90, 90); ga[i] = rf(-1, 6); }
            tm_set_lagen((int)(rnd() % (NT + 2)) - 1, n, sl, ba, rnd() % 5 ? ga : 0);
        }
        else if (was == 7 && rnd() % 20 == 0) tm_play(rnd() % 2);
        else if (was == 8) tm_szene(rnd());
        else if (was == 9) { static const int wichtig[] = {G_BPM, G_SWING, G_DLY_TIME, G_STUTTER, G_FILTER, G_FRES, G_FX2_ART, G_FX2_RATE, G_FX2_TIEFE, G_CLOCK_SRC, G_ROOT, G_TRANSPOSE, G_FOLGE_N, G_FOLGE_STEPS, G_SCALE, G_F0, G_BUILD, G_FILL};
                         int g = wichtig[rnd() % 18]; float v = rf(-3, 400); if (rnd() % 3 == 0) v = rf(0, 1); if (rnd() % 9 == 0) v = rf(-1e6, 1e6); tm_set_g(g, v); }
        else if (was == 10) tm_set_p(rnd() % NT, rnd() % 4 == 0 ? P_SAMPLE : (rnd() % 2 ? P_TYPE : P_TUNE), rnd() % 3 ? rf(0, 40) : rf(-200, 2000));
        if (rnd() % 30 == 0) {                         /* Regie (ab 1.14): Zusatzmuster, Regie-Klänge, Versätze – auch mit Unsinn */
            int w = rnd() % 4;
            if (w == 0) {
                static Step zs[NT * ZU_N];
                for (int i = 0; i < NT * ZU_N; i++) { zs[i].flags = rnd() % 4; zs[i].vel = echt ? 1 + rnd() % 127 : rnd(); zs[i].note = echt ? (int)rf(-24, 24) : (int)rnd();
                    zs[i].len = echt ? 1 + rnd() % 16 : rnd(); zs[i].prob = echt ? 100 : rnd() % 130; zs[i].ratch = echt ? 1 + rnd() % 4 : rnd() % 7; zs[i].mt = echt ? 0 : (int)rnd(); }
                tm_zusatz(rnd() % 256, rnd() % 256, echt ? (int)(rnd() % 16) : (int)(rnd() % 90) - 10, echt ? 1 + (int)(rnd() % 64) : (int)(rnd() % 100) - 10, rnd() % 5 ? zs : 0);
            } else if (w == 1) tm_regie_klang(echt ? 1 + (int)(rnd() % 8) : (int)(rnd() % 12) - 1, echt ? (int)(rnd() % 16) : (int)(rnd() % 300) - 10,
                                              echt ? 1 + (int)(rnd() % 128) : (int)(rnd() % 700) - 10, echt ? rf(0, 1) : rf(-5, 5));
            else if (w == 2) tm_regie_versatz((int)(rnd() % (NT + 3)) - 2, (int)(rnd() % (RV_N + 2)) - 1, echt ? rf(-0.5f, 1) : rf(-20, 20));
            else if (rnd() % 4 == 0) tm_regie_aus();
        }
        if (rnd() % 50 == 0) {                         /* Mastering: Schalter, Profilwerte, Stufe – mit echten oder wilden Werten */
            int id = echt ? (int)(rnd() % MA_N) : (int)(rnd() % (MA_N + 2)) - 1;
            tm_master(id, echt ? rf(-24, 8) : ((rnd() % 4 == 0) ? rf(-1e7, 1e7) : rf(-30, 30)));
        }
        int n = (rnd() % 8 == 0) ? 1 + rnd() % 4096 : 256;
        for (int i = 0; i < n; i++) { inL[i] = rf(-1, 1); inR[i] = rf(-1, 1); }
        int nmi = rnd() % 5 == 0 ? rnd() % 8 : 0;
        for (int i = 0; i < nmi; i++) { mi[i].off = (uint32_t)(i * n / 8); mi[i].len = 3; int t = rnd() % 6;
            mi[i].d[0] = t == 0 ? 0xF8 : t == 1 ? 0xFA : t == 2 ? 0xFC : t == 3 ? 0x90 | (rnd() % 16) : t == 4 ? 0x80 | (rnd() % 16) : 0xFB; mi[i].d[1] = rnd() % 128; mi[i].d[2] = rnd() % 128; }
        int nmo = 0;
        tm_process(n, rnd() % 4 ? inL : 0, rnd() % 4 ? inR : 0, oL, oR, mi, nmi, mo, &nmo, 256);
        for (int i = 0; i < n; i++) if (!(oL[i] >= -1.0f && oL[i] <= 1.0f && oR[i] >= -1.0f && oR[i] <= 1.0f)) { printf("KAPUTTER TON in Runde %ld (Wert %f) nach Aktion %d\n", r, oL[i], was); return 2; }
        float st_[64]; if (rnd() % 16 == 0) tm_state(st_);
    }
    printf("Saat %s: %ld Runden sauber, %d-mal selbst geheilt\n", argc > 1 ? argv[1] : "1", runden, E.geheilt);
    if (echt && E.geheilt) { printf("mit echten Werten darf nie geheilt werden müssen\n"); return 3; }
    return 0;
}
