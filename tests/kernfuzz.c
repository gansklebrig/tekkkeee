// Härtetest für den Klang-Kern: zufällige Regler, Muster, Befehle und MIDI – mit Speicher- und Rechen-Prüfung (ASan/UBSan)
#include "../engine.c"
#include <stdio.h>
static uint32_t z = 12345;
static uint32_t rnd(void) { z ^= z << 13; z ^= z >> 17; z ^= z << 5; return z; }
static float rf(float a, float b) { return a + (b - a) * (rnd() % 100000) / 100000.0f; }
/* Innere Gesundheit: der Ausgang ist am Ende immer auf ±1 begrenzt – ein aufgeschaukeltes Filter oder ein hängengebliebenes
   NaN im Inneren sähe man dort nicht (nur als Dauer-Knacken oder Stille). Darum hier die Zustände selbst ansehen. */
static int gut(float x, float grenze) { return x > -grenze && x < grenze; }
static const char *krank(void) {
    for (int c = 0; c < 2; c++) {
        if (!gut(E.mf[c].ic1, 1e4f) || !gut(E.mf[c].ic2, 1e4f)) return "Master-Tiefpass";
        if (!gut(E.bf[c].ic1, 1e4f) || !gut(E.bf[c].ic2, 1e4f)) return "Master-Hochpass";
        if (!gut(E.gx[c], 1e4f) || !gut(E.gy[c], 1e4f)) return "Gleichanteil-Sperre";
        if (!gut(E.dlp[c], 1e4f) || !gut(E.dhp[c], 1e4f)) return "Echo";
        for (int j = 0; j < 4; j++) if (!gut(E.cst[c][j], 1e4f)) return "Hall";
    }
    if (!gut(E.kdet, 1e8f) || !gut(E.kmit, 200) || !gut(E.kgr, 100) || !(E.lim > 1e-3f && E.lim <= 1.0f)) return "Kleber/Begrenzer";
    if (!gut(AT.lp, 100) || !gut(AT.halbton, 100) || !gut(AT.ph, 2)) return "Stimme stimmen";
    for (int i = 0; i <= NT; i++) if (!gut(E.t[i].f.ic1, 1e5f) || !gut(E.t[i].f.ic2, 1e5f) || !gut(E.t[i].hf.ic1, 1e5f) || !gut(E.t[i].hf.ic2, 1e5f)) return "Spur-Filter";
    return 0;
}
int main(int argc, char **argv) {
    z = argc > 1 ? atoi(argv[1]) : 1;
    long runden = argc > 2 ? atol(argv[2]) : 20000;
    tm_init(48000);
    static float smp[40][30000];
    for (int s = 0; s < 40; s++) { int n = 200 + rnd() % 29000; for (int i = 0; i < n; i++) smp[s][i] = rf(-1, 1) * expf(-i / 4000.0f); tm_set_sample(s, smp[s], n - 1); }
    static float inL[4096], inR[4096], oL[4096], oR[4096];
    MEv mi[64], mo[256];
    {   /* Höchste Töne, die sich einstellen lassen (Oktave, Stimmung, Transponieren ganz oben, hohe Note, Akkord, fett): die Welle
           darf nie schneller laufen als die Abtastung – bis 1.30 wuchs die Phase dann ohne Grenze und die Spur gab Werte von
           mehreren Tausend in die Summe (lautes Krachen, bis der Ton ausklang). */
        for (int w = 0; w < 3; w++) {
            tm_set_p(5, P_TYPE, 1); tm_set_p(5, P_WAVE, w); tm_set_p(5, P_OCT, 4); tm_set_p(5, P_TUNE, 48); tm_set_p(5, P_CHORD, 7); tm_set_p(5, P_FAT, 1); tm_set_p(5, P_VOL, 1);
            tm_set_g(G_TRANSPOSE, 24); tm_trigger(5, 48, 127);
            for (int b = 0; b < 60; b++) { int nmo = 0; tm_process(256, 0, 0, oL, oR, mi, 0, mo, &nmo, 256); if (krank() || !gut((float)E.t[5].ph[0], 2)) { printf("HOHER TON: %s kaputt (Welle %d, Phase %g, Filter %g)\n", krank() ? krank() : "Phase", w, E.t[5].ph[0], E.t[5].f.ic2); return 8; } }
            tm_release(5);
        }
        tm_set_p(5, P_TYPE, 0); tm_set_p(5, P_OCT, 0); tm_set_p(5, P_TUNE, 0); tm_set_p(5, P_CHORD, 0); tm_set_p(5, P_FAT, 0); tm_set_g(G_TRANSPOSE, 0);
    }
    {   /* Dauerbetrieb: Zähler kurz vor ihrem Überlauf (so stehen sie nach 12 Stunden Spiel bzw. gut zwei Tagen mit „Stimme stimmen“) –
           bis 1.32 lief der Schreib-Zeiger der Ton-Erkennung dann ins Negative und schrieb vor seinen Puffer */
        AT.dw = AT_D - 3; E.glatt = 0x7FFFFFF0 & 0xFFFF;
        tm_set_g(G_IN_GAIN, 1); tm_set_g(G_IN_TUNE, 0.8f); tm_set_g(G_IN_MON, 1);
        for (int b = 0; b < 40; b++) { for (int i = 0; i < 256; i++) inL[i] = inR[i] = 0.4f * sinf(0.02f * (float)(b * 256 + i)); int nmo = 0; tm_process(256, inL, inR, oL, oR, mi, 0, mo, &nmo, 256); }
        if (AT.dw < 0 || AT.dw >= AT_D || E.glatt < 0) { printf("ZÄHLER läuft aus dem Ring (%d, %d)\n", AT.dw, E.glatt); return 9; }
        tm_set_g(G_IN_TUNE, 0); tm_set_g(G_IN_GAIN, 0);
    }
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
        if (rnd() % 40 == 0) {                         /* lange Bögen und zweite Stimme (ab 1.44) – auch mit Unsinn */
            static Step ls[LANG_N];
            for (int i = 0; i < LANG_N; i++) { ls[i].flags = rnd() % 4; ls[i].vel = echt ? 1 + rnd() % 127 : rnd(); ls[i].note = echt ? (int)rf(-24, 36) : (int)rnd();
                ls[i].len = echt ? 1 + rnd() % 32 : rnd(); ls[i].prob = 100; ls[i].ratch = echt ? 1 : rnd() % 7; ls[i].mt = echt ? 0 : (int)rnd(); }
            tm_set_lang((int)(rnd() % (NPAT + 2)) - 1, (int)(rnd() % 4) - 1, echt ? (int)(rnd() % 5) * 64 : (int)(rnd() % 300) - 20, rnd() % 9 ? ls : 0);
            if (rnd() % 3 == 0) tm_zweit(rnd() % 2, (int)(rnd() % 10), rf(-1, 3), rf(-2, 2), rf(-5, 5), rf(-2, 2), rf(-2, 2), rf(-2, 2), rnd() % 3, (int)(rnd() % 6) - 2);
            if (rnd() % 7 == 0) tm_zweit(1, 5, 0.0f / 0.0f, 1e30f, -1e30f, 0, 0, 0, 0, 0);
            if (rnd() % 5 == 0) tm_lang_gleich();
        }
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
        if (rnd() % 12 == 0) {                         /* Pads (Sätze, Rausch & Visionen) mit allen Stimm-Effekten: anschlagen, Effekt im Klang wechseln, stoppen */
            int w = rnd() % 8;
            if (w < 3) { if (rnd() % 3 == 0) tm_pad_radio(echt ? rf(0.5f, 2) : rf(-3, 9)); tm_pad(echt ? (int)(rnd() % 40) : (int)(rnd() % 50) - 5, echt ? rf(0.5f, 2) : rf(-2, 9), echt ? rf(0, 1.5f) : rf(-2, 9), rnd() % 2); }
            else if (w < 6) tm_pad_fx(echt ? (int)(rnd() % PFX_N) : (int)(rnd() % (PFX_N + 4)) - 2, echt ? rf(0, 1) : rf(-3, 4));
            else if (w == 6) tm_pad_send(echt ? rf(0, 1) : rf(-3, 4), echt ? rf(0, 1) : rf(-3, 4));
            else if (rnd() % 3 == 0) tm_pad_stop();
        }
        if (rnd() % 40 == 0) {                         /* ein Klang wird im Lauf getauscht (Bank-Wechsel, Mikro-Schnitt, Vorhören) – auch gegen einen winzigen
                                                          oder leeren, während ein Pad oder eine Spur ihn gerade spielt; dazu die gefilterten Fassungen */
            int s = rnd() % 40, kurz = rnd() % 4 == 0;
            int n = kurz ? (int)(rnd() % 6) : 200 + (int)(rnd() % 29000);
            if (!echt && rnd() % 9 == 0) tm_set_sample(s, 0, rnd() % 3 ? 0 : 5000);
            else tm_set_sample(s, smp[s], n > 0 ? n - 1 : 0);
            if (!kurz && rnd() % 2) { tm_set_mip(s, 0, smp[s], n / 2 - 4); if (rnd() % 2) tm_set_mip(s, 1, smp[s], n / 4 - 4); }
            if (!echt && rnd() % 6 == 0) tm_set_mip((int)(rnd() % 44) - 2, (int)(rnd() % 5) - 1, rnd() % 3 ? smp[s] : 0, (int)(rnd() % 9) - 3);
        }
        if (rnd() % 200 == 0) tm_zusatz_aus();
        if (rnd() % 60 == 0) { tm_set_g(G_IN_TUNE, rnd() % 3 ? rf(0, 1) : 0); tm_set_g(G_IN_MON, 1); tm_set_g(G_IN_GAIN, rf(0, 2)); }   /* Stimme stimmen am Eingang */
        if (rnd() % 50 == 0) {                         /* Mastering: Schalter, Profilwerte, Stufe – mit echten oder wilden Werten */
            int id = echt ? (int)(rnd() % MA_N) : (int)(rnd() % (MA_N + 2)) - 1;
            tm_master(id, echt ? rf(-24, 8) : ((rnd() % 4 == 0) ? rf(-1e7, 1e7) : rf(-30, 30)));
        }
        int n = (rnd() % 8 == 0) ? 1 + rnd() % 4096 : 256;
        for (int i = 0; i < n; i++) { inL[i] = rf(-1, 1); inR[i] = rf(-1, 1); }
        if (!echt && rnd() % 400 == 0) {                /* kaputter Eingang (defektes USB-Gerät): NaN, unendlich, riesig */
            for (int i = 0; i < n; i += 1 + rnd() % 50) { int w = rnd() % 4; inL[i] = w == 0 ? NAN : w == 1 ? INFINITY : w == 2 ? -INFINITY : rf(-1e30f, 1e30f); if (rnd() % 2) inR[i] = inL[i]; }
        }
        int nmi = rnd() % 5 == 0 ? rnd() % 8 : 0;
        for (int i = 0; i < nmi; i++) { mi[i].off = (uint32_t)(i * n / 8); mi[i].len = 3; int t = rnd() % 6;
            mi[i].d[0] = t == 0 ? 0xF8 : t == 1 ? 0xFA : t == 2 ? 0xFC : t == 3 ? 0x90 | (rnd() % 16) : t == 4 ? 0x80 | (rnd() % 16) : 0xFB; mi[i].d[1] = rnd() % 128; mi[i].d[2] = rnd() % 128; }
        int nmo = 0;
        tm_process(n, rnd() % 4 ? inL : 0, rnd() % 4 ? inR : 0, oL, oR, mi, nmi, mo, &nmo, 256);
        for (int i = 0; i < n; i++) if (!(oL[i] >= -1.0f && oL[i] <= 1.0f && oR[i] >= -1.0f && oR[i] <= 1.0f)) { printf("KAPUTTER TON in Runde %ld (Wert %f) nach Aktion %d\n", r, oL[i], was); return 2; }
        float st_[64]; if (rnd() % 16 == 0) tm_state(st_);
        if (echt) for (int i = 0; i < n; i++) if (fabsf(oL[i]) > 0.8915f || fabsf(oR[i]) > 0.8915f) {   /* Begrenzer: mit echten Werten nie über −1 dBFS – auch nicht, wenn die Lückenfahne dazukommt */
            printf("ÜBER DER DECKE in Runde %ld: %.4f / %.4f (%.2f dBFS), Mastering %s\n", r, oL[i], oR[i], 20 * log10f(fabsf(oL[i]) > fabsf(oR[i]) ? fabsf(oL[i]) : fabsf(oR[i])), MS.aktiv ? "an" : "aus"); return 10; }
        if (echt && krank()) { printf("INNEN KAPUTT in Runde %ld: %s (mit echten Werten)\n", r, krank()); return 6; }
    }
    /* Lebenszeichen: nach allem Unsinn muss die Maschine mit sauberem Eingang sofort wieder gesund klingen – nichts Kaputtes
       darf irgendwo hängen geblieben sein (dann würde sie jeden Block „heilen“, also dauerhaft schweigen). */
    {
        tm_regie_aus(); tm_pad_stop(); tm_pad_fx(0, 0.5f); tm_play(0);
        tm_set_g(G_VOL, 0.8f); tm_set_g(G_IN_MON, 1); tm_set_g(G_IN_GAIN, 1); tm_set_g(G_IN_VOR, 1); tm_master(MA_AN, z & 2 ? 1 : 0); tm_set_g(G_IN_TUNE, 0.7f); tm_set_g(G_FILTER, 0.5f); tm_set_g(G_STUTTER, 0); tm_set_g(G_BREAKMASK, 0);
        int vorher = 0; double laut = 0;
        for (int b = 0; b < 400; b++) {
            for (int i = 0; i < 256; i++) { inL[i] = 0.3f * sinf(0.03f * (float)(b * 256 + i)); inR[i] = inL[i]; }
            if (b == 100) vorher = E.geheilt;
            int nmo = 0;
            tm_process(256, inL, inR, oL, oR, mi, 0, mo, &nmo, 256);
            if (b >= 100) for (int i = 0; i < 256; i++) laut += fabsf(oL[i]) + fabsf(oR[i]);
        }
        if (E.geheilt != vorher) { printf("KAPUTT GEBLIEBEN: mit sauberem Eingang wird weiter geheilt (%d-mal in 300 Blöcken)\n", E.geheilt - vorher); return 4; }
        if (krank()) { printf("KAPUTT GEBLIEBEN: %s ist nach dem Dauerfeuer nicht wieder gesund\n", krank()); return 7; }
        if (!(laut > 1.0)) { printf("STUMM GEBLIEBEN: der Eingang kommt nach dem Dauerfeuer nicht mehr durch (Summe %g)\n", laut); return 5; }
    }
    printf("Saat %s: %ld Runden sauber, %d-mal selbst geheilt\n", argc > 1 ? argv[1] : "1", runden, E.geheilt);
    if (echt && E.geheilt) { printf("mit echten Werten darf nie geheilt werden müssen\n"); return 3; }
    return 0;
}
