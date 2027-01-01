/* The beach of the title screen: a field of sand heights (4 mm a cell) with wind
   ripples, a trail of footprints, pebbles, shells and the line of weed the tide
   has left, looked at from the height of a man and lit by a low sun.

       gcc -O3 -march=native -ffast-math -fopenmp tools/title/shore.c -o shore -lm
       ./shore OUT.u8

   Writes 2560 x 560 pixels of three bytes, upper edge at the horizon:
   sunlight, light of the sky, colour of the ground (dark weed .. pale shell).
   The water line, wet sand and the colours are up to the shader. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#define PI 3.14159265f
enum { NX = 8200, NZ = 3000, W = 2560, H = 560 };
static const float CELL = 0.004f, X0 = -16.4f, Z0 = 3.2f, EYE = 2.35f, F = 1300, SLOPE = 0.050f, LINE = 12.5f;
static float *G, *C;                                      /* height, colour */
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline unsigned hash(int x, int y) { unsigned h = (unsigned)x * 0x8da6b343u ^ (unsigned)y * 0xd8163841u; h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; h *= 0x27d4eb2du; return h ^ (h >> 16); }
static inline float rnd(int x, int y) { return (hash(x, y) & 0xffffff) / 16777216.0f; }
static float noise(float x, float y) {
    int i = (int)floorf(x), j = (int)floorf(y); x -= i; y -= j; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y);
    float a = rnd(i, j) + (rnd(i + 1, j) - rnd(i, j)) * x, b = rnd(i, j + 1) + (rnd(i + 1, j + 1) - rnd(i, j + 1)) * x; return a + (b - a) * y - 0.5f;
}
static float fbm(float x, float y, int n) { float a = 1, s = 0; for (int i = 0; i < n; i++) { s += a * noise(x, y); a *= 0.5f; float q = 1.6f * x - 1.2f * y + 3.1f; y = 1.2f * x + 1.6f * y + 7.7f; x = q; } return s; }
static inline float *cell(float *f, int i, int j) { return f + (size_t)j * NX + i; }
static float look(const float *f, float x, float z) {
    float u = cl((x - X0) / CELL, 0, NX - 2), w = cl((z - Z0) / CELL, 0, NZ - 2); int i = (int)u, j = (int)w; u -= i; w -= j; const float *p = f + (size_t)j * NX + i;
    return (p[0] * (1 - u) + p[1] * u) * (1 - w) + (p[NX] * (1 - u) + p[NX + 1] * u) * w;
}
/* press a shape into the sand or lay it on top */
static void stamp(float x, float z, float turn, float a, float b, float h, float col, int kind, int seed) {
    float r = 2.2f * fmaxf(a, b), c = cosf(turn), s = sinf(turn);
    for (int j = (int)((z - r - Z0) / CELL); j <= (int)((z + r - Z0) / CELL); j++) for (int i = (int)((x - r - X0) / CELL); i <= (int)((x + r - X0) / CELL); i++) {
        if (i < 0 || j < 0 || i >= NX || j >= NZ) continue;
        float dx = X0 + i * CELL - x, dz = Z0 + j * CELL - z, u = (c * dx + s * dz) / a, v = (-s * dx + c * dz) / b;
        float *g = cell(G, i, j), *k = cell(C, i, j);
        if (kind == 0) {                                  /* bare foot: heel, ball, toes, and a low rim */
            float heel = hypotf((u + 0.62f) / 0.36f, v / 0.62f), ball = hypotf((u - 0.28f) / 0.44f, (v - 0.05f) / 0.95f), arch = hypotf((u + 0.15f) / 0.50f, (v - 0.35f) / 0.42f);
            float d = fminf(fminf(heel, ball), arch * 1.15f);
            for (int t = 0; t < 5; t++) d = fminf(d, hypotf((u - 0.90f + 0.055f * t * t * 0.5f) / 0.13f, (v + 0.62f - 0.31f * t) / 0.19f));
            d += 0.25f * noise(40 * dx + seed, 40 * dz);
            *g += -h * (1 - ss(0.72f, 1.12f, d)) + 0.32f * h * expf(-powf((d - 1.28f) / 0.16f, 2));
        } else if (kind == 1) {                           /* pebble */
            float d = u * u + v * v + 0.3f * noise(60 * dx + seed, 60 * dz); if (d < 1) { *g += h * sqrtf(1 - d); *k = col + 0.10f * noise(200 * dx, 200 * dz + seed); } else if (d < 2) *g -= 0.12f * h * (2 - d);
        } else if (kind == 2) {                           /* shell with ribs */
            float q = hypotf(u, v), an = atan2f(v, u + 0.9f); if (q < 1) { *g += h * (1 - q * q) * (0.86f + 0.14f * cosf(an * 34)); *k = col - 0.10f * (0.5f + 0.5f * cosf(q * 22)); }
        } else {                                          /* strand of weed */
            float m = v - 0.9f * sinf(2.4f * u + seed), q = fabsf(m) * (1.5f + u * u) + fmaxf(0, fabsf(u) - 1) * 6; if (q < 1) { *g += h * (1 - q * q); *k = col + 0.12f * noise(90 * dx, 90 * dz + seed); }
        }
    }
}

int main(int argc, char **argv) {
    G = malloc(sizeof(float) * (size_t)NX * NZ); C = malloc(sizeof(float) * (size_t)NX * NZ);
    #pragma omp parallel for
    for (int j = 0; j < NZ; j++) for (int i = 0; i < NX; i++) {
        float x = X0 + i * CELL, z = Z0 + j * CELL;
        float reach = 8.9f + 0.55f * fbm(x * 0.33f, 4.0f, 3) + 0.10f * fbm(x * 2.1f, 9.0f, 2);      /* how far the sea has come: smooth beyond */
        float dry = ss(reach + 0.15f, reach - 0.5f, z), q = 0.10f * fbm(0.35f * x, 0.35f * z, 3);
        float warp = 1.3f * fbm(0.9f * x + 4, 0.7f * z, 3), phase = 2 * PI * (z * 1.05f + 0.33f * x + warp) / 0.112f, rip = powf(0.5f + 0.5f * sinf(phase + 0.5f * sinf(phase)), 1.3f);
        float where = ss(0.02f, 0.45f, fbm(0.42f * x + 1.5f, 0.42f * z + 8.8f, 3) + 0.22f) * ss(reach - 0.3f, reach - 1.8f, z);
        float h = 0.45f * q * (0.4f + 0.6f * dry) + 0.0085f * rip * where;
        h += dry * (0.016f * fbm(5.5f * x, 5.5f * z, 3) + 0.0055f * fbm(28 * x, 28 * z, 3)) + 0.0016f * fbm(90 * x, 90 * z, 2) * (0.35f + 0.65f * dry);
        *cell(G, i, j) = h;
        *cell(C, i, j) = 0.52f + 0.10f * fbm(1.3f * x, 1.3f * z, 4) + 0.10f * fbm(60 * x, 60 * z, 2) + 0.16f * (rnd(i, j) - 0.5f);
    }
    int n = 0;
    for (float s = -15; s < 15; s += 0.66f, n++) {        /* somebody has walked along the water, somebody else came down to it */
        float z = 7.75f + 0.35f * sinf(0.45f * s), a = atanf(0.16f * cosf(0.45f * s)); int l = n & 1;
        stamp(s + 0.05f * noise(s, 3), z + (l ? 0.10f : -0.10f), a + (l ? 0.10f : -0.10f), 0.135f, l ? 0.052f : -0.052f, 0.022f, 0, 0, n);
    }
    for (float s = 0; s < 6.2f; s += 0.62f, n++) { int l = n & 1; float x = -3.1f - 0.34f * s + (l ? 0.10f : -0.10f), z = 3.5f + 0.95f * s; stamp(x, z, 1.92f + (l ? 0.1f : -0.1f), 0.140f, l ? 0.054f : -0.054f, 0.027f, 0, 0, n); }
    for (int i = 0; i < 1500; i++) {                      /* what the tide has left */
        float x = X0 + 0.5f + rnd(i, 1) * 31.8f, line = 8.95f + 0.55f * fbm(x * 0.33f, 4.0f, 3) + 0.10f * fbm(x * 2.1f, 9.0f, 2), spread = rnd(i, 2) < 0.72f ? 0.16f : 1.5f;
        float z = line + spread * (rnd(i, 3) + rnd(i, 4) - 1) * (spread > 1 ? 1.6f : 1), k = rnd(i, 5), turn = rnd(i, 6) * 2 * PI, s = 0.5f + rnd(i, 7);
        if (k < 0.50f) stamp(x, z, turn, 0.055f * s, 0.013f * s, 0.007f, 0.13f, 3, i);
        else if (k < 0.80f) stamp(x, z, turn, 0.011f * s, 0.008f * s, 0.008f * s, 0.25f + 0.4f * rnd(i, 8), 1, i);
        else stamp(x, z, turn, 0.019f * s, 0.015f * s, 0.009f * s, 0.95f, 2, i);
    }
    for (int i = 0; i < 260; i++) { float x = X0 + rnd(i, 11) * 32.8f, z = 3.6f + 5.0f * rnd(i, 12); int shell = rnd(i, 13) < 0.3f; stamp(x, z, 6 * rnd(i, 14), 0.014f, 0.011f, 0.009f, shell ? 0.95f : 0.25f + 0.45f * rnd(i, 15), shell ? 2 : 1, i); }

    float el = 3.4f * PI / 180, az = atanf(480 / F), sx = cosf(el) * sinf(az), sy = sinf(el), sz = cosf(el) * cosf(az);
    unsigned char *out = calloc(W * H, 3);
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float A[3] = {0, 0, 0};
        for (int s = 0; s < 9; s++) {
            float dx = (x + (s % 3 + 0.5f) / 3 - 1280) / F, dy = -(y + (s / 3 + 0.5f) / 3) / F;
            float z0 = (EYE - SLOPE * LINE - 0.10f) / (-dy - SLOPE);      /* where the ray comes down to the sand: EYE + z dy = SLOPE (LINE - z) + relief */
            if (-dy - SLOPE < 0.02f || z0 > 15.0f) { z0 = 15.1f; }
            float z = fmaxf(z0, Z0 + 0.02f), g = 0;
            if (z < 15.0f) for (int k = 0; k < 90; k++) { g = look(G, z * dx, z); float over = EYE + z * dy - SLOPE * (LINE - z) - g; if (over < 0.0006f) break; z += fmaxf(0.0025f, 0.55f * over / (-dy - SLOPE + 0.45f)); }
            z = fminf(z, 15.1f);
            float px = z * dx, e = 0.006f, hx = (look(G, px + e, z) - look(G, px - e, z)) / (2 * e), hz = (look(G, px, z + e) - look(G, px, z - e)) / (2 * e) - SLOPE;
            float nn = 1 / sqrtf(1 + hx * hx + hz * hz), lit = fmaxf(0, (-hx * sx + sy - hz * sz) * nn), open = 1, t = 0.012f; g = look(G, px, z);
            for (int k = 0; k < 42; k++) {                /* does anything stand between here and the sun? */
                float q = look(G, px + sx * t, z + sz * t), over = g + sy * t + SLOPE * sz * t - q + 0.0015f; open = fminf(open, 0.5f + over / (0.030f * t + 0.001f)); if (open <= 0) { open = 0; break; } t *= 1.13f;
            }
            float around = 0; for (int k = 0; k < 8; k++) { float a = k * PI / 4; around += look(G, px + 0.05f * cosf(a), z + 0.05f * sinf(a)) + look(G, px + 0.016f * cosf(a), z + 0.016f * sinf(a)); }
            float hollow = cl(1 - 26 * fmaxf(0, around / 16 - g), 0.25f, 1), sky = (0.62f + 0.38f * nn - 0.22f * hz) * hollow;
            A[0] += lit * cl(open, 0, 1); A[1] += sky; A[2] += look(C, px, z);
        }
        unsigned char *o = out + 3 * (y * W + x);
        o[0] = (unsigned char)(255 * cl(sqrtf(A[0] / 9), 0, 1)); o[1] = (unsigned char)(255 * cl(A[1] / 9 * 0.8f, 0, 1)); o[2] = (unsigned char)(255 * cl(A[2] / 9, 0, 1));
    }
    FILE *f = fopen(argv[1], "wb"); fwrite(out, 3, W * H, f); fclose(f);
    return 0;
}
