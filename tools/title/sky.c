/* Evening sky over the sea for the title screen, computed from scratch: light
   scattered by air, haze and ozone around a round earth, and three layers of
   clouds lit by the low sun and by the sky (marched through volume noise).

       gcc -O3 -march=native -ffast-math -fopenmp tools/title/sky.c -o sky -lm
       ./sky OUT.f32 ELEVATION [SCALE] [SEED]

   ELEVATION = height of the sun above the horizon in degrees, SEED = another
   field of clouds (the game uses 31.7). Writes linear RGB
   as floats, 2560 x 800 (times SCALE), horizon at the lower edge. sky.py turns
   it into the picture of the game. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PI 3.14159265358979f
enum { TW = 256, TH = 128, MS = 32, MW = 512, MH = 192 };
typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { V a = {x, y, z}; return a; }
static inline V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V mul(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline V sc(V a, float k) { return v(a.x * k, a.y * k, a.z * k); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V ex(V a) { return v(expf(-a.x), expf(-a.y), expf(-a.z)); }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }

/* ---------------------------------------------------------------- air ---- */
static const float RG = 6360, RT = 6460;                 /* km */
static const V RAY = {5.802e-3f, 13.558e-3f, 33.1e-3f};
static const V OZO = {0.650e-3f, 1.881e-3f, 0.085e-3f};
static const float MIE_S = 0.0085f, MIE_A = 0.0010f, MIE_H = 1.25f, MIE_G = 0.78f;
static V trans[TH][TW], multi[MS][MS];
static V SUN;                                            /* direction towards the sun */

typedef struct { V ray, ext; float mie; } Air;
static inline Air air(float h) {
    Air a; float r = expf(-h / 8.0f), m = expf(-h / MIE_H), o = fmaxf(0, 1 - fabsf(h - 25) / 15);
    a.ray = sc(RAY, r); a.mie = MIE_S * m;
    a.ext = add(add(a.ray, sc(OZO, o)), sc(v(1, 1, 1), (MIE_S + MIE_A) * m));
    return a;
}
static inline float hit(double r, double mu, double R) { /* distance to a shell from inside, or to the ground from above (-1 = none) */
    double d = r * r * (mu * mu - 1) + R * R;
    if (d < 0) return -1;
    d = sqrt(d);
    return R < r ? (-r * mu - d > 0 ? -r * mu - d : -1) : -r * mu + d;
}
static V trans_at(float h, float mu) {                   /* sunlight that arrives at height h; fades out below the horizon */
    float r = RG + cl(h, 0.0f, 99.9f), mh = -sqrtf(fmaxf(0, 1 - RG * RG / (r * r)));
    float s = ss(-0.0047f, 0.0047f, mu - mh);
    if (s <= 0) return v(0, 0, 0);
    float u = sqrtf(cl((mu - mh) / (1 - mh), 0, 1)) * (TW - 1), w = sqrtf(h < 0 ? 0 : h / 100) * (TH - 1);
    int i = (int)cl(u, 0, TW - 2), j = (int)cl(w, 0, TH - 2); float a = u - i, b = w - j;
    V p = add(sc(trans[j][i], 1 - a), sc(trans[j][i + 1], a)), q = add(sc(trans[j + 1][i], 1 - a), sc(trans[j + 1][i + 1], a));
    return sc(add(sc(p, 1 - b), sc(q, b)), s);
}
static V multi_at(float h, float mu) {
    float u = cl((mu * 0.5f + 0.5f) * (MS - 1), 0, MS - 1.001f), w = cl(h / 100 * (MS - 1), 0, MS - 1.001f);
    int i = (int)u, j = (int)w; float a = u - i, b = w - j;
    return add(sc(add(sc(multi[j][i], 1 - a), sc(multi[j][i + 1], a)), 1 - b), sc(add(sc(multi[j + 1][i], 1 - a), sc(multi[j + 1][i + 1], a)), b));
}
static inline float hg(float c, float g) { return (1 - g * g) / (4 * PI * powf(1 + g * g - 2 * g * c, 1.5f)); }
static inline float rayleigh(float c) { return 3 / (16 * PI) * (1 + c * c); }

/* light collected along a ray from p, up to distance end; *T = what is left of the light from there */
static V gather(V p, V d, float end, int n, V *T) {
    V L = v(0, 0, 0); *T = v(1, 1, 1);
    float c = dot(d, SUN), pr = rayleigh(c), pm = 0.92f * hg(c, MIE_G) + 0.08f * hg(c, 0.965f), last = 0;
    for (int i = 0; i < n; i++) {
        float t1 = (i + 1.0f) / n; t1 = end * t1 * t1; float dt = t1 - last, t = last + 0.5f * dt; last = t1;
        V q = add(p, sc(d, t)); q.y += RG; float r = len(q), h = r - RG, ms = dot(q, SUN) / r;
        Air a = air(h); V step = ex(sc(a.ext, dt)), sun = trans_at(h, ms);
        V S = add(mul(sun, add(sc(a.ray, pr), sc(v(1, 1, 1), a.mie * pm))), mul(multi_at(h, ms), add(a.ray, sc(v(1, 1, 1), a.mie))));
        V got = v(S.x * (1 - step.x) / a.ext.x, S.y * (1 - step.y) / a.ext.y, S.z * (1 - step.z) / a.ext.z);
        L = add(L, mul(*T, got)); *T = mul(*T, step);
    }
    return L;
}
static void tables(void) {
    for (int j = 0; j < TH; j++) for (int i = 0; i < TW; i++) {
        float h = powf(j / (TH - 1.0f), 2) * 99.99f, r = RG + h, mh = -sqrtf(fmaxf(0, 1 - RG * RG / (r * r)));
        float mu = mh + powf(i / (TW - 1.0f), 2) * (1 - mh), end = hit(r, mu, RT); V o = v(0, 0, 0);
        for (int k = 0; k < 200; k++) { float t = end * (k + 0.5f) / 200, q = sqrtf(r * r + t * t + 2 * r * t * mu); o = add(o, sc(air(fmaxf(0, q - RG)).ext, end / 200)); }
        trans[j][i] = ex(o);
    }
    V keep = SUN;
    #pragma omp parallel for
    for (int j = 0; j < MS; j++) for (int i = 0; i < MS; i++) {    /* light scattered many times (after S. Hillaire, 2020) */
        float h = 0.01f + j / (MS - 1.0f) * 99.9f, ms = i / (MS - 1.0f) * 2 - 1, r = RG + h; V L = v(0, 0, 0), F = v(0, 0, 0), sun = v(sqrtf(1 - ms * ms), ms, 0);
        for (int a = 0; a < 8; a++) for (int b = 0; b < 8; b++) {
            float y = 1 - 2 * (a + 0.5f) / 8, f = 2 * PI * (b + 0.5f) / 8, q = sqrtf(1 - y * y); V d = v(q * cosf(f), y, q * sinf(f));
            float g = hit(r, y, RG), end = g > 0 ? g : hit(r, y, RT), dt = end / 20; V T = v(1, 1, 1);
            for (int k = 0; k < 20; k++) {
                float t = (k + 0.5f) * dt; V p = v(d.x * t, r + d.y * t, d.z * t); float rr = len(p), hh = rr - RG, m = dot(p, sun) / rr;
                Air A = air(hh); V s = add(A.ray, sc(v(1, 1, 1), A.mie)), step = ex(sc(A.ext, dt)), sl = trans_at(hh, m);
                V in = v((1 - step.x) / A.ext.x, (1 - step.y) / A.ext.y, (1 - step.z) / A.ext.z);
                L = add(L, sc(mul(mul(T, in), mul(s, sl)), 1 / (4 * PI))); F = add(F, mul(mul(T, in), s)); T = mul(T, step);
            }
            if (g > 0) { V p = v(d.x * g, r + d.y * g, d.z * g); float m = dot(p, sun) / len(p); L = add(L, sc(mul(T, trans_at(0, m)), 0.06f / PI * fmaxf(m, 0))); }
        }
        L = sc(L, 1 / 64.0f); F = sc(F, 1 / 64.0f);
        multi[j][i] = v(L.x / (1 - F.x), L.y / (1 - F.y), L.z / (1 - F.z));
    }
    SUN = keep;
}

/* -------------------------------------------------------------- noise ---- */
static inline unsigned hash(int x, int y, int z) {
    unsigned h = (unsigned)x * 0x8da6b343u ^ (unsigned)y * 0xd8163841u ^ (unsigned)z * 0xcb1ab31fu;
    h ^= h >> 13; h *= 0x5bd1e995u; h ^= h >> 15; h *= 0x27d4eb2du; return h ^ (h >> 16);
}
static inline float grad(unsigned h, float x, float y, float z) {
    static const float G[16][3] = {{1,1,0},{-1,1,0},{1,-1,0},{-1,-1,0},{1,0,1},{-1,0,1},{1,0,-1},{-1,0,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,-1,-1},{1,1,0},{-1,1,0},{0,-1,1},{0,-1,-1}};
    const float *g = G[h & 15]; return g[0] * x + g[1] * y + g[2] * z;
}
static float perlin(float x, float y, float z) {         /* about -1 .. 1 */
    int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); x -= i; y -= j; z -= k;
    float u = x * x * x * (x * (x * 6 - 15) + 10), w = y * y * y * (y * (y * 6 - 15) + 10), t = z * z * z * (z * (z * 6 - 15) + 10), r[2];
    for (int c = 0; c < 2; c++) {
        float a = mixf(grad(hash(i, j, k + c), x, y, z - c), grad(hash(i + 1, j, k + c), x - 1, y, z - c), u);
        float b = mixf(grad(hash(i, j + 1, k + c), x, y - 1, z - c), grad(hash(i + 1, j + 1, k + c), x - 1, y - 1, z - c), u);
        r[c] = mixf(a, b, w);
    }
    return mixf(r[0], r[1], t);
}
static float fbm(float x, float y, float z, int n) {
    float a = 0.5f, s = 0;
    for (int i = 0; i < n; i++) { s += a * perlin(x, y, z); a *= 0.5f; float q = 2.03f * x + 11.3f; z = 2.01f * z + 3.7f; y = 2.02f * y + 7.1f; x = q; }
    return s;
}
static float cells(float x, float y, float z) {          /* 1 in the middle of a cell, 0 at its edge */
    int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); float best = 9;
    for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) for (int c = -1; c < 2; c++) {
        unsigned h = hash(i + a, j + b, k + c);
        float dx = i + a + (h & 1023) / 1023.0f - x, dy = j + b + (h >> 10 & 1023) / 1023.0f - y, dz = k + c + (h >> 20 & 1023) / 1023.0f - z, d = dx * dx + dy * dy + dz * dz;
        if (d < best) best = d;
    }
    return 1 - cl(sqrtf(best), 0, 1);
}

/* ------------------------------------------------------------- clouds ---- */
typedef struct { float base, top, sigma, step; int kind; } Layer;
static const Layer LAYERS[3] = {{0.75f, 3.1f, 22, 0.10f, 0}, {3.7f, 4.45f, 13, 0.055f, 1}, {8.6f, 9.3f, 0.55f, 0.20f, 2}};
static float sun_az, SEED = 0;

static float density(const Layer *l, V p, float h, int fine) {
    float u = (h - l->base) / (l->top - l->base);
    if (u <= 0 || u >= 1) return 0;
    if (l->kind == 0) {                                  /* a far row of heaped clouds, open where the sun goes down */
        float dist = sqrtf(p.x * p.x + p.z * p.z), az = atan2f(p.x, p.z) - sun_az;
        float where = ss(38, 55, dist) * (1 - ss(150, 190, dist));
        if (where <= 0) return 0;
        float big = fbm(p.x * 0.050f + 3.1f, 0.2f, p.z * 0.032f + 8.0f, 3);
        float gap = 1 - 0.95f * expf(-powf((az + 0.010f) / 0.085f, 2));
        float tall = cl(0.20f + 1.55f * (big + 0.10f), 0, 1) * gap;                    /* how high it has grown here */
        float body = cells(p.x * 0.36f, p.y * 0.45f, p.z * 0.36f) * 0.62f + cells(p.x * 0.85f + 5, p.y * 0.95f, p.z * 0.85f) * 0.30f;
        float shape = body + 0.55f * fbm(p.x * 0.5f, p.y * 0.6f, p.z * 0.5f, fine ? 6 : 3);
        float need = 0.30f + 0.62f * u / fmaxf(tall, 0.02f) * 0.75f - 0.10f * ss(0.25f, 0, u);
        return where * ss(0.0f, 0.10f, u) * cl((shape - need) * 4.0f, 0, 1) * (tall > 0.03f);
    }
    if (l->kind == 1) {                                  /* fleecy clouds in rows */
        float wx = p.x + 1.1f * fbm(p.x * 0.11f, 1.7f, p.z * 0.11f, 2), wz = p.z + 1.1f * fbm(p.x * 0.11f + 9, 4.2f, p.z * 0.11f, 2);
        float a = 0.86f * wx + 0.51f * wz, b = -0.51f * wx + 0.86f * wz;               /* along and across the rows */
        float dist = sqrtf(p.x * p.x + p.z * p.z), side = (atan2f(p.x, p.z) - sun_az) / 0.34f;
        float field = fbm(p.x * 0.040f + 1.9f + SEED, 3.3f, p.z * 0.040f + 6.4f, 4) + 0.02f - 0.17f * ss(14, 46, dist) * expf(-side * side);      /* thinner towards the sun */
        float cover = ss(-0.04f, 0.34f, field);
        if (cover <= 0.01f) return 0;
        float row = 0.5f + 0.5f * sinf(b * 5.4f + 1.9f * fbm(a * 0.5f, 0, b * 0.3f, 2));
        float c = cells(a * 0.95f, h * 1.1f, b * 1.55f);
        float s = 0.60f * c + 0.20f * row + 0.62f * fbm(a * 1.9f, h * 2.6f, b * 2.5f, fine ? 6 : 3) + 0.42f * cover;
        float round = 1 - powf(fabsf(2 * u - 0.80f) / 1.25f, 2);
        return cl((s * (0.55f + 0.45f * round) - 0.60f) * 2.6f, 0, 1) * ss(0, 0.16f, cover) * ss(0, 0.14f, u) * ss(1, 0.7f, u);
    }
    /* ice: long combed strands */
    float wx = p.x + 5.0f * fbm(p.x * 0.035f, 7.7f, p.z * 0.035f, 3), wz = p.z + 5.0f * fbm(p.x * 0.035f + 5, 2.7f, p.z * 0.035f, 3);
    float a = 0.94f * wx + 0.34f * wz, b = -0.34f * wx + 0.94f * wz;
    float veil = ss(-0.10f, 0.36f, fbm(p.x * 0.022f + 7.0f, 0.5f, p.z * 0.022f + 2.2f, 3) + 0.06f);
    float comb = 0.5f + 0.9f * fbm(a * 0.07f, h * 0.9f, b * 0.95f, fine ? 6 : 4);
    return veil * powf(cl(comb - 0.16f, 0, 1), 1.9f) * sinf(PI * u);
}

static V up_light[24], down_light;                       /* light of the sky from above by height, and from the sea */

static V cloud_light(const Layer *l, V p, float h, float c, float dens) {
    V q = v(p.x, p.y + RG, p.z); float r = len(q), ms = dot(q, SUN) / r;
    V sun = trans_at(h, ms);
    float tau = 0, t = 0, dt = l->kind == 2 ? 0.25f : 0.045f; int n = l->kind == 2 ? 5 : 9;
    for (int i = 0; i < n; i++) {
        V s = add(p, sc(SUN, t + 0.5f * dt)); float hs = len(v(s.x, s.y + RG, s.z)) - RG;
        tau += density(l, s, hs, i < 3) * l->sigma * dt; t += dt; dt *= 1.62f;
    }
    float L = 0, a = 1, b = 1, g = 1;
    for (int i = 0; i < 5; i++) {                        /* light scattered again and again goes further and in all directions */
        L += a * expf(-tau * b) * (0.72f * hg(c, 0.80f * g) + 0.28f * hg(c, -0.22f * g)); a *= 0.62f; b *= 0.34f; g *= 0.55f;
    }
    float u = cl((h - l->base) / (l->top - l->base), 0, 1), deep = expf(-1.1f * dens * (1 - u));
    V up = up_light[(int)cl(h * 2, 0, 23)];
    return add(sc(sun, L), sc(add(sc(up, 0.35f + 0.65f * u * deep), sc(down_light, 1 - 0.7f * u)), 1 / (4 * PI)));
}

static V pixel(V d, unsigned seed) {
    V cam = v(0, 0.002f, 0); float mu = d.y, c = dot(d, SUN);
    V L = v(0, 0, 0), T = v(1, 1, 1);                    /* from the clouds, and what they let through */
    float jitter = (hash(seed, 7, 3) & 65535) / 65536.0f;
    for (int k = 0; k < 3; k++) {
        const Layer *l = &LAYERS[k];
        float t0 = hit(RG + 0.002f, mu, RG + l->base), t1 = hit(RG + 0.002f, mu, RG + l->top);
        if (k == 0) { if (t1 < 38) continue; if (t0 < 38) t0 = 38; if (t1 > 190) t1 = 190; if (t0 > t1) continue; }
        if (t0 > 420) continue;
        float dt = fmaxf(l->step, (t1 - t0) / (k == 0 ? 420 : 90)) ; int n = (int)((t1 - t0) / dt) + 1; if (n > 480) n = 480; dt = (t1 - t0) / n;
        V sumL = v(0, 0, 0); float tr = 1, far = 0, w = 0;
        for (int i = 0; i < n && tr > 0.004f; i++) {
            float t = t0 + (i + jitter) * dt; V p = add(cam, sc(d, t)); float h = len(v(p.x, p.y + RG, p.z)) - RG;
            float q = density(l, p, h, 1);
            if (q <= 0.002f) continue;
            float s = expf(-q * l->sigma * dt); V in = cloud_light(l, p, h, c, q);
            sumL = add(sumL, sc(in, tr * (1 - s))); far += t * tr * (1 - s); w += tr * (1 - s); tr *= s;
        }
        if (w <= 0) continue;
        V ta, haze = gather(cam, d, far / w, 24, &ta);   /* air between us and the cloud */
        V seen = add(mul(sumL, ta), sc(haze, w));
        L = add(L, mul(T, seen)); T = sc(T, tr);
    }
    V t; V sky = gather(cam, d, hit(RG + 0.002f, mu, RT), 48, &t);
    return add(L, mul(T, sky));
}

int main(int argc, char **argv) {
    float el = atof(argv[2]) * PI / 180, k = argc > 3 ? atof(argv[3]) : 1, f = 1300;
    int W = (int)(2560 * k), H = (int)(800 * k), AA = k >= 1 ? 2 : 1;
    if (argc > 4) SEED = atof(argv[4]);
    sun_az = atanf(480 / f);                              /* the sun stands 480 px right of the middle */
    SUN = v(cosf(el) * sinf(sun_az), sinf(el), cosf(el) * cosf(sun_az));
    tables();
    for (int i = 0; i < 24; i++) {                        /* mean light of the upper half of the sky */
        V s = v(0, 0, 0), t;
        for (int a = 0; a < 6; a++) for (int b = 0; b < 12; b++) { float y = (a + 0.5f) / 6, w = 2 * PI * (b + 0.5f) / 12, q = sqrtf(1 - y * y); V p = v(0, i * 0.5f + 0.01f, 0);
            s = add(s, gather(p, v(q * cosf(w), y, q * sinf(w)), hit(RG + p.y, y, RT), 24, &t)); }
        up_light[i] = sc(s, 2 * PI / 72);
    }
    down_light = sc(add(up_light[0], sc(trans_at(0, SUN.y), fmaxf(0.02f, SUN.y))), 0.12f);
    float *out = malloc(sizeof(float) * 3 * W * H);
    #pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        V s = v(0, 0, 0);
        for (int a = 0; a < AA * AA; a++) {
            float px = (x + (a % AA + 0.5f) / AA) / k - 1280, py = 800 - (y + (a / AA + 0.5f) / AA) / k;
            V d = v(px, fmaxf(py, 0.4f), f); d = sc(d, 1 / len(d)); s = add(s, pixel(d, x * 4 + a + (unsigned)y * 20000));
        }
        s = sc(s, 1.0f / (AA * AA)); memcpy(out + 3 * (y * W + x), &s, 12);
    }
    FILE *o = fopen(argv[1], "wb"); fwrite(out, 12, W * H, o); fclose(o);
    V t0 = trans_at(0.002f, SUN.y); printf("%s: sun %.4f %.4f %.4f, sky from above %.4f %.4f %.4f\n", argv[1], t0.x, t0.y, t0.z, up_light[0].x, up_light[0].y, up_light[0].z);
    return 0;
}
