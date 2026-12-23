/* Flying above the clouds: makes a full round picture of the sky with real 3D clouds.
   gcc -O3 -march=native -ffast-math -fopenmp sky.c -o sky -lm ; ./sky out.pfm width samples height_km [seed]
   Row 0 is straight up, the sun stands at azimuth AZ, elevation EL. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 160
#define M 1024
typedef struct { float x, y, z; } V;
static float base[N][N][N], fine[N][N][N], cov[M][M];
static float LO = 1.2f, HI = 3.3f; static V sun;
static unsigned hs(unsigned a) { a ^= a >> 16; a *= 0x7feb352du; a ^= a >> 15; a *= 0x846ca68bu; return a ^ (a >> 16); }
static float h3(int x, int y, int z, int s) { return (hs(x * 73856093u ^ y * 19349663u ^ z * 83492791u ^ s * 2654435761u) & 0xffffff) / 16777216.f; }
static int md(int a, int n) { a %= n; return a < 0 ? a + n : a; }
static float worley(float x, float y, float z, int p, int s) { int X = floorf(x), Y = floorf(y), Z = floorf(z); float b = 9; for (int i = -1; i < 2; i++) for (int j = -1; j < 2; j++) for (int k = -1; k < 2; k++) { int a = md(X + i, p), c = md(Y + j, p), d = md(Z + k, p); float u = X + i + h3(a, c, d, s) - x, v = Y + j + h3(a, c, d, s + 1) - y, w = Z + k + h3(a, c, d, s + 2) - z, q = u * u + v * v + w * w; if (q < b) b = q; } return 1 - fminf(1, sqrtf(b)); }
static float vn(float x, float y, float z, int p, int s) { int X = floorf(x), Y = floorf(y), Z = floorf(z); float a = x - X, b = y - Y, c = z - Z; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10); c = c * c * c * (c * (c * 6 - 15) + 10); float r = 0; for (int i = 0; i < 8; i++) { int u = i & 1, v = i >> 1 & 1, w = i >> 2; r += (u ? a : 1 - a) * (v ? b : 1 - b) * (w ? c : 1 - c) * h3(md(X + u, p), md(Y + v, p), md(Z + w, p), s); } return r; }
static float tri(float g[N][N][N], float x, float y, float z) { x -= floorf(x); y -= floorf(y); z -= floorf(z); x *= N; y *= N; z *= N; int X = x, Y = y, Z = z; float a = x - X, b = y - Y, c = z - Z; X %= N; Y %= N; Z %= N; int U = (X + 1) % N, Q = (Y + 1) % N, W = (Z + 1) % N;
  float l = (g[X][Y][Z] * (1 - c) + g[X][Y][W] * c) * (1 - b) + (g[X][Q][Z] * (1 - c) + g[X][Q][W] * c) * b, r = (g[U][Y][Z] * (1 - c) + g[U][Y][W] * c) * (1 - b) + (g[U][Q][Z] * (1 - c) + g[U][Q][W] * c) * b; return l * (1 - a) + r * a; }
static float two(float x, float z) { x -= floorf(x); z -= floorf(z); x *= M; z *= M; int X = x, Z = z; float a = x - X, b = z - Z; X %= M; Z %= M; int U = (X + 1) % M, W = (Z + 1) % M; return (cov[X][Z] * (1 - b) + cov[X][W] * b) * (1 - a) + (cov[U][Z] * (1 - b) + cov[U][W] * b) * a; }
static float ss(float a, float b, float x) { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }
static float dens(V p, int full) { /* p in km, p.y height above the ground */
  float h = (p.y - LO) / (HI - LO); if (h <= 0 || h >= 1) return 0; float c = two(p.x / 34, p.z / 34); float top = .22f + .78f * ss(.42f, .95f, c); if (h > top) return 0;
  float d = c * 1.20f - .20f; d *= ss(0, .10f, h) * ss(top, top * .55f, h) + .0f; if (d <= 0) return 0; float b = tri(base, p.x / 5.3f, p.y / 5.3f, p.z / 5.3f); d = d - (1 - b) * .62f; if (d <= 0) return 0;
  if (full) { float f = tri(fine, p.x / 1.15f, p.y / 1.15f, p.z / 1.15f); d -= (1 - f) * .20f * (1 - fminf(1, d * 1.6f)); if (d <= 0) return 0; } return fminf(1, d * 3.2f); }
static float hg(float c, float g) { return (1 - g * g) / (4 * 3.14159f * powf(1 + g * g - 2 * g * c, 1.5f)); }
static void sky(V d, float *o) { float y = d.y < 0 ? 0 : d.y; float k = powf(1 - y, 5.5f), q = powf(1 - y, 22); float z[3] = {.055f, .165f, .44f}, m[3] = {.20f, .42f, .78f}, w[3] = {.72f, .84f, .98f}; for (int i = 0; i < 3; i++) o[i] = z[i] + (m[i] - z[i]) * k + (w[i] - m[i]) * q;
  float c = d.x * sun.x + d.y * sun.y + d.z * sun.z; if (c < 0) c = 0; float g = .55f * powf(c, 24) + .16f * powf(c, 5) + 5 * powf(c, 1500); o[0] += g; o[1] += g * .93f; o[2] += g * .80f; }
static void trace(V org, V d, float j3, float *O) { float eye = org.y; sky(d, O);

    if (d.y < -.0005f) { float hz[3]; V e = d; e.y = 0; sky(e, hz); float tg = -eye / d.y, fg = 1 - expf(-tg / 26); float g2 = two((org.x + d.x * tg) / 90 + .3f, (org.z + d.z * tg) / 90 + .6f); float gr[3] = {.030f + .05f * g2, .075f + .065f * g2, .13f + .05f * g2}; for (int i = 0; i < 3; i++) O[i] = gr[i] * (1 - fg) + hz[i] * fg * .92f;
      float t0 = fmaxf(0, (eye - HI) / -d.y), t1 = (eye - LO) / -d.y; if (t1 > 170) t1 = 170; float Tr = 1, L[3] = {0}, tm = 0, tw = 0; if (t0 < t1) { float ct = d.x * sun.x + d.y * sun.y + d.z * sun.z; float t = t0; float st = fmaxf(.022f, t0 * .0042f); t += st * j3; int k = 0; while (t < t1 && Tr > .012f && k++ < 900) { V p = {org.x + d.x * t, eye + d.y * t, org.z + d.z * t}; float D = dens(p, t < 45); if (D > 0) { float sg = D * 26, tau = 0, q = .035f, a = 0; for (int l = 0; l < 7; l++) { a += q; V u = {p.x + sun.x * a, p.y + sun.y * a, p.z + sun.z * a}; tau += dens(u, l < 3 && t < 25) * 26 * q; q *= 1.55f; }
              float lum = 0, al = 1, be = 1, ga = 1; for (int o = 0; o < 4; o++) { lum += al * expf(-tau * be) * (.72f * hg(ct, .72f * ga) + .28f * hg(ct, -.22f * ga)); al *= .62f; be *= .30f; ga *= .5f; } float h = (p.y - LO) / (HI - LO), am = .16f + .62f * h; float x = expf(-sg * st), w = Tr * (1 - x); float sc[3] = {9.0f * lum * 1.0f + am * .46f, 9.0f * lum * .955f + am * .60f, 9.0f * lum * .885f + am * .82f}; for (int i = 0; i < 3; i++) L[i] += w * sc[i]; tm += w * t; tw += w; Tr *= x; } float dd = D > 0 ? 1 : 1.7f; st = fmaxf(.022f, t * .0042f); t += st * dd; } }
      if (tw > 0) { float a = 1 - expf(-(tm / tw) / 62); for (int i = 0; i < 3; i++) { float x = L[i] / tw; x = x * (1 - a) + hz[i] * a * .97f; O[i] = O[i] * Tr + x * tw; } } }
}
int main(int n, char **v) { int W = atoi(v[2]), S = atoi(v[3]), H = W / 2; float eye = atof(v[4]); int seed = n > 5 ? atoi(v[5]) : 1; float EL = 38 * .0174533f, AZ = 128 * .0174533f; sun = (V){cosf(EL) * sinf(AZ), sinf(EL), cosf(EL) * cosf(AZ)};
#pragma omp parallel for schedule(dynamic)
  for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) for (int k = 0; k < N; k++) { float x = i / (float)N, y = j / (float)N, z = k / (float)N; float w = worley(x * 5, y * 5, z * 5, 5, seed) * .52f + worley(x * 10, y * 10, z * 10, 10, seed + 7) * .30f + worley(x * 20, y * 20, z * 20, 20, seed + 14) * .18f, p = vn(x * 4, y * 4, z * 4, 4, seed + 21) * .5f + vn(x * 8, y * 8, z * 8, 8, seed + 22) * .3f + vn(x * 16, y * 16, z * 16, 16, seed + 23) * .2f; base[i][j][k] = fminf(1, fmaxf(0, (w * .7f + p * .5f - .12f) * 1.15f)); fine[i][j][k] = worley(x * 6, y * 6, z * 6, 6, seed + 31) * .5f + worley(x * 13, y * 13, z * 13, 13, seed + 32) * .3f + worley(x * 27, y * 27, z * 27, 27, seed + 33) * .2f; }
#pragma omp parallel for
  for (int i = 0; i < M; i++) for (int k = 0; k < M; k++) { float x = i / (float)M, z = k / (float)M, s = 0, a = .5f, t = 0; int p = 5; float wx = vn(x * 6, z * 6, 3.3f, 6, seed + 50) - .5f, wz = vn(x * 6, z * 6, 5.3f, 6, seed + 51) - .5f; for (int o = 0; o < 6; o++) { s += a * vn((x + wx * .12f) * p + 40, .5f + o, (z + wz * .12f) * p + 40, p, seed + 40 + o); t += a; a *= .56f; p *= 2; } cov[i][k] = fminf(1, fmaxf(0, (s / t - .30f) * 2.3f)); }
  if (n > 6) { /* many small pictures: v[6] = list of cameras: x y z (km), right, up, back (9 numbers), focal length in pixels; W x v[7] pixels, written one after another as floats */
    int h = atoi(v[7]); FILE *l = fopen(v[6], "r"), *o = fopen(v[1], "wb"); float *I = malloc(W * h * 12), q[13]; int f0 = 0; while (1) { int ok = 0; for (int i = 0; i < 13; i++) ok += fscanf(l, "%f", q + i); if (ok != 13) break;
#pragma omp parallel for schedule(dynamic, 4)
      for (int r = 0; r < h; r++) for (int c = 0; c < W; c++) { float A[3] = {0}; unsigned R = hs(r * W + c + 99 + f0 * 7919); for (int s = 0; s < S; s++) { R = hs(R + s + 1); float x = (c + (R & 1023) / 1024.f - W * .5f) / q[12], y = (h * .5f - r - (R >> 10 & 1023) / 1024.f) / q[12]; V d = {q[3] * x + q[6] * y - q[9], q[4] * x + q[7] * y - q[10], q[5] * x + q[8] * y - q[11]}; float k = 1 / sqrtf(d.x * d.x + d.y * d.y + d.z * d.z); d.x *= k; d.y *= k; d.z *= k; float O[3]; trace((V){q[0], q[1], q[2]}, d, (R >> 20 & 1023) / 1024.f, O); for (int i = 0; i < 3; i++) A[i] += O[i] / S; } for (int i = 0; i < 3; i++) I[(r * W + c) * 3 + i] = A[i]; }
      fwrite(I, 12, W * h, o); f0++; } fclose(o); return 0; }
  float *I = calloc(W * H * 3, 4);
#pragma omp parallel for schedule(dynamic, 4)
  for (int r = 0; r < H; r++) for (int c = 0; c < W; c++) { float A[3] = {0}; unsigned R = hs(r * W + c + 99); int up = r < H / 2 - 2; int SS = up ? 1 : S; for (int s = 0; s < SS; s++) {
    R = hs(R + s + 1); float j1 = (R & 1023) / 1024.f, j2 = (R >> 10 & 1023) / 1024.f, j3 = (R >> 20 & 1023) / 1024.f; if (up) j1 = j2 = .5f; float th = (r + j1) / H * 3.14159265f, ph = (c + j2) / W * 6.2831853f; V d = {sinf(th) * sinf(ph), cosf(th), sinf(th) * cosf(ph)}; float O[3]; trace((V){0, eye, 0}, d, j3, O);
    for (int i = 0; i < 3; i++) A[i] += O[i] / SS; } for (int i = 0; i < 3; i++) I[(r * W + c) * 3 + i] = A[i]; }
  FILE *f = fopen(v[1], "wb"); fprintf(f, "PF\n%d %d\n-1.0\n", W, H); for (int r = H - 1; r >= 0; r--) fwrite(I + r * W * 3, 4, W * 3, f); fclose(f); return 0; }
