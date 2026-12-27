/* Bends the flat picture onto the curved glass, adds picture faults, and lays the casing on top, in one pass.
   Optional: robco.py falls back to slower drawing without it. Build: gcc -O3 -march=native -shared -fPIC -o warp.so warp.c -pthread */
#include <stdint.h>
#include <stdlib.h>
#include <pthread.h>
typedef uint32_t u32;
#ifdef __SSE2__
#include <emmintrin.h>
typedef __m128i px;   /* one pixel as four 16 bit numbers */
static inline px wide(u32 c) { return _mm_unpacklo_epi8(_mm_cvtsi32_si128((int)c), _mm_setzero_si128()); }
static inline u32 pack(px p) { return (u32)_mm_cvtsi128_si32(_mm_packus_epi16(p, p)); }
static inline px scale(px p, int f) { return _mm_srli_epi16(_mm_mullo_epi16(p, _mm_set1_epi16((short)f)), 8); }   /* f: 0..256 */
static inline px add(px a, px b) { return _mm_add_epi16(a, b); }   /* pack() stops at 255 */
static inline px limit(px a) { return _mm_min_epi16(a, _mm_set1_epi16(255)); }
static inline px brighter(px a, px b) { return _mm_max_epi16(a, b); }
static inline px sample(const u32 *S, int st, int w, int h, int fx, int y, int fy) {   /* fx in 1/256 pixels, fy 0..127 */
    if (fx < 0) fx = 0; else if (fx > (w - 2) * 256) fx = (w - 2) * 256;
    const u32 *p = S + (size_t)y * st + (fx >> 8), *q = y + 1 < h ? p + st : p; __m128i z = _mm_setzero_si128();
    __m128i a = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)p), z), b = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)q), z);
    a = _mm_add_epi16(a, _mm_srai_epi16(_mm_mullo_epi16(_mm_sub_epi16(b, a), _mm_set1_epi16((short)fy)), 7)); b = _mm_unpackhi_epi64(a, a);
    return _mm_and_si128(_mm_add_epi16(a, _mm_srai_epi16(_mm_mullo_epi16(_mm_sub_epi16(b, a), _mm_set1_epi16((short)((fx & 255) >> 1))), 7)), _mm_set_epi16(0, 0, 0, 0, 0, 255, 255, 255));
}
#else
typedef struct { int v[3]; } px;
#define EACH for (int i = 0; i < 3; i++)
static inline px wide(u32 c) { px r; EACH r.v[i] = c >> 8 * i & 255; return r; }
static inline u32 pack(px p) { u32 r = 0; EACH r |= (u32)(p.v[i] > 255 ? 255 : p.v[i]) << 8 * i; return r; }
static inline px scale(px p, int f) { EACH p.v[i] = p.v[i] * f >> 8; return p; }
static inline px add(px a, px b) { EACH a.v[i] += b.v[i]; return a; }
static inline px limit(px a) { EACH if (a.v[i] > 255) a.v[i] = 255; return a; }
static inline px brighter(px a, px b) { EACH if (b.v[i] > a.v[i]) a.v[i] = b.v[i]; return a; }
static inline px sample(const u32 *S, int st, int w, int h, int fx, int y, int fy) {
    if (fx < 0) fx = 0; else if (fx > (w - 2) * 256) fx = (w - 2) * 256;
    const u32 *p = S + (size_t)y * st + (fx >> 8), *q = y + 1 < h ? p + st : p; px a = wide(p[0]), b = wide(p[1]), c = wide(q[0]), d = wide(q[1]); int f = (fx & 255) >> 1;
    EACH { int t = a.v[i] * 128 + (c.v[i] - a.v[i]) * fy, u = b.v[i] * 128 + (d.v[i] - b.v[i]) * fy; a.v[i] = (t * 128 + (u - t) * f) >> 14; }
    return a;
}
#endif
typedef struct { const u32 *S, *O; u32 *D; int st, w, h, x1, y1, x2, y2; const float *kx, *ky; const int *off; const uint8_t *gain, *noise; int roll, ghost; u32 tint, seed; } job;
static void *strip(void *v) {
    const job *j = v; const u32 *S = j->S, *O = j->O; u32 *D = j->D, rnd = j->seed; int st = j->st, w = j->w, h = j->h, x1 = j->x1, x2 = j->x2, roll = j->roll, ghost = j->ghost;
    const float *kx = j->kx, *ky = j->ky, cx = w / 2.f, cy = h / 2.f; const int *off = j->off; const uint8_t *gain = j->gain, *noise = j->noise; u32 tint = j->tint;
    px glow = wide(tint);
    for (int y = j->y1; y < j->y2; y++) {
        const u32 *o = O + (size_t)y * st; u32 *d = D + (size_t)y * st; float Y = y + .5f - cy;
        for (int x = x1; x < x2; x++) {
            u32 c = o[x], a = c >> 24;
            if (a == 255) { d[x] = c; continue; }
            float fy = cy + Y * kx[x] - .5f; if (fy < 0) fy = 0; else if (fy > h - 1) fy = h - 1;
            int r = (int)fy, f = (int)((fy - r) * 128), fx = (int)(cx * 256 + (x + .5f - cx) * ky[r]) - 128; px p;
            if (off) {
                int s = roll ? (r + roll) % h : r; fx += off[r]; p = sample(S, st, w, h, fx, s, f);
                if (ghost) p = brighter(p, scale(sample(S, st, w, h, fx - ghost * 256, s, f), 120));
                if (gain[r] != 128) { int g = gain[r]; p = g < 128 ? scale(p, g * 2) : limit(add(p, scale(p, (g - 128) * 2))); }
                if (noise[r]) { rnd ^= rnd << 13; rnd ^= rnd >> 17; rnd ^= rnd << 5; int n = (int)(rnd & 255) * noise[r] >> 8; p = limit(add(p, scale(glow, n * n >> 8))); }
            } else p = sample(S, st, w, h, fx, r, f);
            d[x] = pack(add(scale(p, 256 - (int)a), wide(c))) | 0xff000000;
        }
    }
    return 0;
}
/* off: sideways shift of each row in 1/256 pixels. gain: 128 is normal. noise: 0..255. All three may be NULL together. */
void warp(const u32 *S, const u32 *O, u32 *D, int st, int w, int h, int x1, int y1, int x2, int y2, float curve,
          const int *off, const uint8_t *gain, const uint8_t *noise, int roll, int ghost, u32 tint, u32 seed) {
    enum { MAX = 4 }; float cx = w / 2.f, cy = h / 2.f, *kx = malloc(sizeof(float) * (w + h)), *ky = kx + w; pthread_t t[MAX]; job j[MAX]; int ok[MAX] = {0};
    if (!kx) return;
    for (int x = 0; x < w; x++) { float t = (x + .5f - cx) / cx; kx[x] = 1 / (1 - curve * t * t); }
    for (int y = 0; y < h; y++) { float t = (y + .5f - cy) / cy; ky[y] = 256 / (1 - curve * t * t); }
    int n = (x2 - x1) * (y2 - y1) > 60000 ? MAX : 1;   /* small areas are not worth starting threads for */
    for (int i = 0; i < n; i++) j[i] = (job){S, O, D, st, w, h, x1, y1 + (y2 - y1) * i / n, x2, y1 + (y2 - y1) * (i + 1) / n, kx, ky, off, gain, noise, roll, ghost, tint, (seed + 7919u * i) | 1};
    for (int i = 1; i < n; i++) ok[i] = !pthread_create(&t[i], 0, strip, &j[i]);
    strip(&j[0]);
    for (int i = 1; i < n; i++) { if (ok[i]) pthread_join(t[i], 0); else strip(&j[i]); }
    free(kx);
}
