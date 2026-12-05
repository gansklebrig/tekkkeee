/* Kleinster nötiger Ersatz für math.h im WebAssembly-Bau: einfache Funktionen sind WebAssembly-Befehle,
   die übrigen (sin, tan, exp, pow) liefert der Browser. */
#ifndef TM_MATH_H
#define TM_MATH_H
float sinf(float); float cosf(float); float tanf(float); float tanhf(float); float expf(float); float exp2f(float); float log2f(float); float powf(float, float); double pow(double, double);
#define sqrtf(x) __builtin_sqrtf(x)
#define fabsf(x) __builtin_fabsf(x)
#define fabs(x) __builtin_fabs(x)
#define floorf(x) __builtin_floorf(x)
#define floor(x) __builtin_floor(x)
#define ceil(x) __builtin_ceil(x)
#define lrintf(x) ((long)__builtin_nearbyintf(x))
#endif
