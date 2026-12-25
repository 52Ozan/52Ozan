// Zifir: dönen (Kerr) kara delik için ışık yolu motoru.
//
// Kameradan çıkan her ışın, Kerr-Schild koordinatlarında Hamilton denklemleriyle geriye doğru
// izlenir (RK4). Yol boyunca türbülanslı, hacimsel diskin ışıması ve soğurması toplanır; kaçan
// ışınlar bükülmüş yönleriyle gökyüzüne, yutulanlar olay ufkuna gider. Birimler: G = c = M = 1.
#include "simd.h"
#include <omp.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>

enum {
#define P(n, c) p_##n, p_##n##_last = p_##n + (c) - 1,
#include "params.def"
#undef P
  p_count
};

static const float INV2PI = 0.15915494f;

// ---- kara cisim renkleri --------------------------------------------------
static const int NLUT = 1024;
static float LUTR[NLUT + 1], LUTG[NLUT + 1], LUTB[NLUT + 1];
static double gs(double x, double m, double s1, double s2) {
  double t = (x - m) / (x < m ? s1 : s2);
  return exp(-0.5 * t * t);
}
static void init_lut() {
  for (int i = 0; i <= NLUT; i++) {
    double T = 600.0 * pow(2.0, 7.0 * i / NLUT);  // 600 K .. 76800 K
    double X = 0, Y = 0, Z = 0;
    for (double l = 380; l <= 780; l += 5) {
      double b = pow(l, -5) / (exp(1.4387769e7 / (l * T)) - 1.0);
      X += b * (1.056 * gs(l, 599.8, 37.9, 31.0) + 0.362 * gs(l, 442.0, 16.0, 26.7) - 0.065 * gs(l, 501.1, 20.4, 26.2));
      Y += b * (0.821 * gs(l, 568.8, 46.9, 40.5) + 0.286 * gs(l, 530.9, 16.3, 31.1));
      Z += b * (1.217 * gs(l, 437.0, 11.8, 36.0) + 0.681 * gs(l, 459.0, 26.0, 13.8));
    }
    double r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z;
    double g = -0.9689 * X + 1.8758 * Y + 0.0415 * Z;
    double b = 0.0557 * X - 0.2040 * Y + 1.0570 * Z;
    r = std::max(r, 0.0); g = std::max(g, 0.0); b = std::max(b, 0.0);
    double L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    r /= L; g /= L; b /= L;
    double k = 1.0 + 0.60 / (1.0 + pow(T / 4600.0, 4.0)) + 0.95 / (1.0 + pow(8200.0 / T, 5.0));
    double R = pow(r, k), G = pow(g, k * 1.04), B = pow(b, k);
    L = 0.2126 * R + 0.7152 * G + 0.0722 * B;
    LUTR[i] = R / L; LUTG[i] = G / L; LUTB[i] = B / L;
  }
}
SI void bbody(vf T, vf& r, vf& g, vf& b) {
  vf u = clamp((vlog2(vmax(T, 1.f)) - vf(9.2288187f)) * vf(NLUT / 7.0f), 0.f, NLUT - 0.01f);
  __m512i i = _mm512_cvttps_epi32(u.v);
  r = _mm512_i32gather_ps(i, LUTR, 4);
  g = _mm512_i32gather_ps(i, LUTG, 4);
  b = _mm512_i32gather_ps(i, LUTB, 4);
}

// ---- gökyüzü ---------------------------------------------------------------
struct Star { float x, y, z, f, r, g, b; };
static std::vector<Star> STARS;
static std::vector<int> BIN0;          // hücre başlangıçları
static const int NR = 512;             // enlem satırları
static int ROWCOL[NR], ROWOFF[NR + 1];
struct Mip { int w, h; std::vector<float> d; };
static std::vector<Mip> SKY;

SI int star_bin(float x, float y, float z) {
  float th = acosf(std::max(-1.f, std::min(1.f, z)));
  int row = std::min(NR - 1, (int)(th / (float)M_PI * NR));
  float ph = atan2f(y, x) * INV2PI; if (ph < 0) ph += 1;
  int col = std::min(ROWCOL[row] - 1, (int)(ph * ROWCOL[row]));
  return ROWOFF[row] + col;
}
static const double GN[3] = {0.32, -0.52, 0.792};   // galaksi düzleminin normali (yaklaşık birim)
static const double GC[3] = {0.80, 0.60, 0.07};     // galaksi merkezinin yönü

static void gal_basis(double n[3], double c[3], double e[3]) {
  double l = sqrt(GN[0]*GN[0]+GN[1]*GN[1]+GN[2]*GN[2]);
  for (int i = 0; i < 3; i++) n[i] = GN[i] / l;
  double d = GC[0]*n[0]+GC[1]*n[1]+GC[2]*n[2];
  double s = 0;
  for (int i = 0; i < 3; i++) { c[i] = GC[i] - d * n[i]; s += c[i] * c[i]; }
  s = sqrt(s);
  for (int i = 0; i < 3; i++) c[i] /= s;
  e[0] = n[1]*c[2]-n[2]*c[1]; e[1] = n[2]*c[0]-n[0]*c[2]; e[2] = n[0]*c[1]-n[1]*c[0];
}
static float n3(float x, float y, float z, int seed) {
  vf r = pnoise(vf(x), vf(y), vf(z), 0, vi(seed));
  return _mm512_cvtss_f32(r.v);
}
static float fbm1(float x, float y, float z, int oct, float gain, int seed) {
  float s = 0, a = 1, f = 1;
  for (int i = 0; i < oct; i++) { s += a * n3(x * f, y * f, z * f, seed + i * 101); a *= gain; f *= 2.03f; }
  return s;
}
// Samanyolu benzeri dağınık ışık ve toz; döner: r,g,b ve toz geçirgenliği
static void milky(double x, double y, double z, float o[4]) {
  double n[3], c[3], e[3]; gal_basis(n, c, e);
  float gz = x*n[0]+y*n[1]+z*n[2], gx = x*c[0]+y*c[1]+z*c[2], gy = x*e[0]+y*e[1]+z*e[2];
  float b = asinf(std::max(-1.f, std::min(1.f, gz)));
  float cl = gx / std::max(1e-4f, sqrtf(gx*gx+gy*gy));       // merkeze yakınlık
  float w1 = fbm1(gx*2.2f, gy*2.2f, gz*2.2f, 5, 0.55f, 11);
  float w2 = fbm1(gx*5.0f+3, gy*5.0f, gz*9.0f, 7, 0.58f, 57);
  float w3 = fbm1(gx*3.1f-7, gy*3.1f, gz*5.5f, 8, 0.60f, 211);
  float bb = b + 0.05f * w1;
  float width = 0.105f + 0.09f * powf(std::max(0.f, 0.5f + 0.5f * cl), 3.f);
  float band = expf(-fabsf(bb) / width) * (0.30f + 0.70f * powf(0.5f + 0.5f * cl, 1.6f));
  float bulge = expf(-(b*b/0.045f + acosf(std::max(-1.f,std::min(1.f,cl)))*acosf(std::max(-1.f,std::min(1.f,cl)))/0.16f));
  float clouds = std::max(0.f, 0.72f + 0.95f * w2 + 0.3f * w1);
  float lane = expf(-powf((bb + 0.012f) / (0.055f + 0.03f * w1), 2.f));
  float dust = std::max(0.f, w3 + 0.42f) * (0.25f + 1.55f * lane);
  float tr = expf(-2.6f * dust * dust * (0.4f + 0.9f * lane) - 0.9f * lane * std::max(0.f, w3 + 0.15f));
  float I = band * clouds + 0.85f * bulge * (0.8f + 0.5f * w2);
  float warm = std::min(1.f, 0.30f + 0.9f * bulge + 0.25f * (0.5f + 0.5f * cl));
  float red = 1.f - tr;
  o[0] = I * (0.80f + 0.32f * warm) * powf(tr, 0.75f) + 0.004f;
  o[1] = I * (0.86f + 0.02f * warm) * powf(tr, 1.05f) + 0.004f;
  o[2] = I * (1.05f - 0.40f * warm) * powf(tr, 1.45f) + 0.006f;
  float ha = std::max(0.f, fbm1(gx*7.f+20, gy*7.f, gz*12.f, 5, 0.55f, 401) - 0.42f) * band * 2.4f;
  o[0] += ha * 0.9f; o[1] += ha * 0.12f; o[2] += ha * 0.30f;
  o[3] = tr;
  (void)red;
}
static bool READY = false;
static void mip_kur() {
  while (SKY.back().h > 16) {
    const Mip& a = SKY.back(); Mip b; b.w = a.w / 2; b.h = a.h / 2; b.d.resize((size_t)b.w * b.h * 3);
#pragma omp parallel for
    for (int j = 0; j < b.h; j++) for (int i = 0; i < b.w; i++) for (int k = 0; k < 3; k++) {
      auto A = [&](int y, int x) { return a.d[((size_t)y * a.w + x) * 3 + k]; };
      b.d[((size_t)j * b.w + i) * 3 + k] = 0.25f * (A(2*j, 2*i) + A(2*j+1, 2*i) + A(2*j, 2*i+1) + A(2*j+1, 2*i+1));
    }
    SKY.push_back(b);
  }
}
// Hazır bir gökyüzü haritası yükler (eşdikdörtgen; satır: kutup açısı, sütun: boylam)
extern "C" void zifir_gok(const float* rgb, int w, int h) { SKY.clear(); Mip m; m.w = w; m.h = h; m.d.assign(rgb, rgb + (size_t)w * h * 3); SKY.push_back(std::move(m)); mip_kur(); }
extern "C" void zifir_gal(double* o) { gal_basis(o, o + 3, o + 6); }
// Çok ölçekli gürültü; tur 0: bulut, 1: sırt (ipliksi). p: n adet x, y, z
extern "C" void zifir_gurultu(const float* p, long n, int oct, float kazanc, float kat, int tur, int seed, float* out) {
#pragma omp parallel for schedule(static)
  for (long i = 0; i < n; i += 16) {
    alignas(64) float x[16] = {0}, y[16] = {0}, z[16] = {0}, o[16]; int m = (int)std::min(16L, n - i);
    for (int k = 0; k < m; k++) { x[k] = p[(i + k) * 3]; y[k] = p[(i + k) * 3 + 1]; z[k] = p[(i + k) * 3 + 2]; }
    vf X = _mm512_load_ps(x), Y = _mm512_load_ps(y), Z = _mm512_load_ps(z), s(0.f), ag(1.f); float a = 1, f = 1;
    for (int k = 0; k < oct; k++) {
      vf q = pnoise(X * vf(f), Y * vf(f), Z * vf(f), 0, vi(seed + k * 101));
      if (tur == 0) s = s + vf(a) * q; else { vf r = vf(1.f) - vabs(q) * vf(2.1f); r = r * vabs(r); s = s + vf(a) * r * ag; ag = clamp(r * vf(1.6f), 0.f, 1.f); }
      a *= kazanc; f *= kat;
    }
    _mm512_store_ps(o, s.v); for (int k = 0; k < m; k++) out[i + k] = o[k];
  }
}
static void dizinle(const std::vector<Star>& s) {
  BIN0.assign(ROWOFF[NR] + 1, 0);
  std::vector<int> id(s.size());
  for (size_t i = 0; i < s.size(); i++) { id[i] = star_bin(s[i].x, s[i].y, s[i].z); BIN0[id[i] + 1]++; }
  for (size_t i = 0; i + 1 < BIN0.size(); i++) BIN0[i + 1] += BIN0[i];
  std::vector<int> pos(BIN0.begin(), BIN0.end() - 1);
  STARS.resize(s.size());
  for (size_t i = 0; i < s.size(); i++) STARS[pos[id[i]]++] = s[i];
}
static void init_sky(int nstar) {
  for (int r = 0; r < NR; r++) ROWCOL[r] = std::max(1, (int)(2 * NR * sin((r + 0.5) * M_PI / NR)));
  ROWOFF[0] = 0;
  for (int r = 0; r < NR; r++) ROWOFF[r + 1] = ROWOFF[r] + ROWCOL[r];
  if (SKY.empty()) {   // dışarıdan harita verilmediyse sade bir Samanyolu
  // dağınık ışık haritası
  Mip m; m.w = 4096; m.h = 2048; m.d.resize((size_t)m.w * m.h * 3);
#pragma omp parallel for schedule(dynamic, 16)
  for (int j = 0; j < m.h; j++)
    for (int i = 0; i < m.w; i++) {
      double th = (j + 0.5) * M_PI / m.h, ph = (i + 0.5) * 2 * M_PI / m.w;
      float o[4]; milky(sin(th) * cos(ph), sin(th) * sin(ph), cos(th), o);
      for (int k = 0; k < 3; k++) m.d[((size_t)j * m.w + i) * 3 + k] = o[k];
    }
  SKY.push_back(m);
  mip_kur();
  }
  // yıldızlar
  std::mt19937 rng(20140711);
  std::uniform_real_distribution<double> U(0, 1);
  std::normal_distribution<double> N(0, 1);
  std::vector<Star> s; s.reserve(nstar);
  double n[3], c[3], e[3]; gal_basis(n, c, e);
  while ((int)s.size() < nstar) {
    double x, y, z;
    if (U(rng) < 0.40) {
      z = 2 * U(rng) - 1; double p = 2 * M_PI * U(rng), q = sqrt(1 - z * z); x = q * cos(p); y = q * sin(p);
    } else {
      double p = 2 * M_PI * U(rng);
      if (U(rng) < 0.45) p = 0.75 * N(rng);
      double b = -log(1 - U(rng)) * 0.13 * (U(rng) < 0.5 ? 1 : -1);
      if (fabs(b) > 1.5) continue;
      double cb = cos(b), sb = sin(b), A = cb * cos(p), B = cb * sin(p);
      x = A*c[0]+B*e[0]+sb*n[0]; y = A*c[1]+B*e[1]+sb*n[1]; z = A*c[2]+B*e[2]+sb*n[2];
    }
    double u = U(rng);
    double F = 0.016 * pow(1 - u, -1.0 / 1.02);
    F = std::min(F, 260.0);
    if (F < 6) {  // sönük yıldızları toz örtüsü seyreltir
      float o[4]; milky(x, y, z, o);
      if (U(rng) > 0.15 + 0.85 * o[3]) continue;
    }
    double T = exp(log(5600.0) + 0.42 * N(rng));
    if (F > 8 && U(rng) < 0.55) T = 9000 + 14000 * U(rng);
    T = std::min(std::max(T, 2600.0), 28000.0);
    int k = (int)(std::min(1.0, log2(T / 600.0) / 7.0) * NLUT);
    Star t; t.x = x; t.y = y; t.z = z; t.f = F;
    float sm = 0.35f; // renk doygunluğunu biraz kıs
    t.r = LUTR[k] * (1 - sm) + sm; t.g = LUTG[k] * (1 - sm) + sm; t.b = LUTB[k] * (1 - sm) + sm;
    s.push_back(t);
  }
  dizinle(s);
  READY = true;
}
extern "C" void zifir_yildiz_ekle(const float* q, int n) {   // n x (x, y, z, akı, r, g, b)
  std::vector<Star> s(STARS); s.reserve(s.size() + n); for (int i = 0; i < n; i++, q += 7) s.push_back({q[0], q[1], q[2], q[3], q[4], q[5], q[6]}); dizinle(s);
}
extern "C" void zifir_init(int nstar) {
  if (READY) return;
  init_lut();
  init_sky(nstar);
}
SI void sky_sample(int lev, vf x, vf y, vf z, vf& r, vf& g, vf& b) {
  const Mip& m = SKY[lev];
  vf ph = vatan2(y, x) * vf(INV2PI); ph = sel(ph < vf(0.f), ph + vf(1.f), ph);
  vf th = vatan2(vsqrt(x * x + y * y), z) * vf(1.f / (float)M_PI);
  vf u = ph * vf(m.w) - vf(0.5f), v = clamp(th * vf(m.h) - vf(0.5f), 0.f, m.h - 1.001f);
  vf fu = vfloor(u), fv = vfloor(v); vf a = u - fu, c = v - fv;
  __m512i iu = toint(fu).v, iv = toint(fv).v, W = _mm512_set1_epi32(m.w);
  __m512i iu0 = _mm512_mask_add_epi32(iu, _mm512_cmplt_epi32_mask(iu, _mm512_setzero_si512()), iu, W);
  __m512i iu1 = _mm512_add_epi32(iu, _mm512_set1_epi32(1));
  iu1 = _mm512_mask_sub_epi32(iu1, _mm512_cmpge_epi32_mask(iu1, W), iu1, W);
  iu0 = _mm512_mask_sub_epi32(iu0, _mm512_cmpge_epi32_mask(iu0, W), iu0, W);
  __m512i r0 = _mm512_mullo_epi32(iv, W), r1 = _mm512_add_epi32(r0, W), three = _mm512_set1_epi32(3);
  __m512i i00 = _mm512_mullo_epi32(_mm512_add_epi32(r0, iu0), three), i10 = _mm512_mullo_epi32(_mm512_add_epi32(r0, iu1), three);
  __m512i i01 = _mm512_mullo_epi32(_mm512_add_epi32(r1, iu0), three), i11 = _mm512_mullo_epi32(_mm512_add_epi32(r1, iu1), three);
  const float* d = m.d.data(); vf o[3];
  for (int k = 0; k < 3; k++) {
    vf A = _mm512_i32gather_ps(i00, d + k, 4), B = _mm512_i32gather_ps(i10, d + k, 4);
    vf C = _mm512_i32gather_ps(i01, d + k, 4), D = _mm512_i32gather_ps(i11, d + k, 4);
    o[k] = mix(mix(A, B, a), mix(C, D, a), c);
  }
  r = o[0]; g = o[1]; b = o[2];
}

// ---- Kerr geometrisi --------------------------------------------------------
static void metric(const double X[3], double a, double g[4][4], double* rr = nullptr) {
  double x = X[0], y = X[1], z = X[2];
  double b = x*x + y*y + z*z - a*a, D = sqrt(b*b + 4*a*a*z*z), r2 = 0.5 * (b + D), r = sqrt(r2);
  double f = 2 * r / D, id = 1 / (r2 + a*a);
  double k[4] = {1, (r*x + a*y) * id, (r*y - a*x) * id, z / r};
  for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) g[i][j] = f * k[i] * k[j] + (i == j ? (i ? 1.0 : -1.0) : 0.0);
  if (rr) *rr = r;
}
static double dotg(const double g[4][4], const double* a, const double* b) {
  double s = 0; for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) s += g[i][j] * a[i] * b[j]; return s;
}
struct Tetrad { double pos[3]; float q[4][4]; double r; };  // q[k][mu]: indisi indirilmiş (u, sağ, yukarı, ileri)
static void gram(const double g[4][4], const double* u, double e[3][4], const int ord[3]) {
  for (int o = 0; o < 3; o++) {
    double* v = e[ord[o]];
    double d = dotg(g, v, u); for (int i = 0; i < 4; i++) v[i] += d * u[i];
    for (int q = 0; q < o; q++) { double* w = e[ord[q]]; double c = dotg(g, v, w); for (int i = 0; i < 4; i++) v[i] -= c * w[i]; }
    double n = sqrt(dotg(g, v, v)); for (int i = 0; i < 4; i++) v[i] /= n;
  }
}
// fall: 0 = asılı duran gözlemci, 1 = serbest düşen (Kerr-Schild) gözlemci; vel: buna göre ek hız (c birimi)
static Tetrad make_tetrad(const double pos[3], const double ax[9], double fall, const double vel[3], double a) {
  Tetrad T; double g[4][4]; memcpy(T.pos, pos, 24); metric(pos, a, g, &T.r);
  double x = pos[0], y = pos[1], z = pos[2], r = T.r;
  double f = 2 * r / (r*r + a*a*z*z/(r*r)), id = 1 / (r*r + a*a);
  double k[3] = {(r*x + a*y) * id, (r*y - a*x) * id, z / r}, al = 1 / sqrt(1 + f);
  double un[4] = {al * (1 + f), -al * f * k[0], -al * f * k[1], -al * f * k[2]}, u[4];
  double us[4] = {0, 0, 0, 0};
  if (g[0][0] < -1e-6) us[0] = 1 / sqrt(-g[0][0]); else fall = 1;
  for (int i = 0; i < 4; i++) u[i] = (1 - fall) * us[i] + fall * un[i];
  double n = sqrt(-dotg(g, u, u)); for (int i = 0; i < 4; i++) u[i] /= n;
  double v2 = vel[0]*vel[0] + vel[1]*vel[1] + vel[2]*vel[2];
  if (v2 > 0) {
    double e[3][4] = {{0,1,0,0},{0,0,1,0},{0,0,0,1}}; const int o[3] = {0,1,2}; gram(g, u, e, o);
    double G = 1 / sqrt(1 - v2);
    for (int i = 0; i < 4; i++) u[i] = G * (u[i] + vel[0]*e[0][i] + vel[1]*e[1][i] + vel[2]*e[2][i]);
  }
  double e[3][4];
  for (int k2 = 0; k2 < 3; k2++) { e[k2][0] = 0; for (int i = 0; i < 3; i++) e[k2][i + 1] = ax[k2 * 3 + i]; }
  const int o[3] = {2, 1, 0}; gram(g, u, e, o);
  const double* V[4] = {u, e[0], e[1], e[2]};
  for (int q = 0; q < 4; q++) for (int m = 0; m < 4; m++) { double s = 0; for (int i = 0; i < 4; i++) s += g[m][i] * V[q][i]; T.q[q][m] = s; }
  return T;
}

struct St { vf x, y, z, px, py, pz; };
struct Dv { vf x, y, z, t, px, py, pz; };
// Işık yolu denklemleri. H = 1/2 (p² - pt²) - 1/2 f (k·p - pt)²
SI vf rhs(const St& s, vf pt, vf a, Dv& d) {
  vf a2 = a * a, z2 = s.z * s.z;
  vf b = s.x * s.x + s.y * s.y + z2 - a2;
  vf D2 = b * b + vf(4.f) * a2 * z2;
  vf D = D2 * rsqrt(vmax(D2, 1e-12f));
  vf r2 = vf(0.5f) * (b + D);
  vf ir = rsqrt(vmax(r2, 1e-9f));
  vf r = r2 * ir, iS = rcp(D);
  vf f = vf(2.f) * r * iS, id = rcp(r2 + a2);
  vf kx = (r * s.x + a * s.y) * id, ky = (r * s.y - a * s.x) * id, kz = s.z * ir;
  vf S = kx * s.px + ky * s.py + kz * s.pz - pt, fS = f * S;
  d.x = s.px - fS * kx; d.y = s.py - fS * ky; d.z = s.pz - fS * kz; d.t = fS - pt;
  vf rs = r * iS, rx = s.x * rs, ry = s.y * rs, rz = s.z * (r2 + a2) * ir * iS;
  vf az2 = a2 * z2, ir2 = ir * ir, iS2 = iS * iS;
  vf c1 = vf(2.f) * (vf(3.f) * az2 - r2 * r2) * ir2 * iS2;
  vf tr = vf(2.f) * r;
  vf A = id * (s.px * (s.x - tr * kx) + s.py * (s.y - tr * ky)) - s.pz * s.z * ir2;
  vf h2 = vf(0.5f) * S * S, cm = h2 * c1 + fS * A;
  d.px = cm * rx + fS * id * (r * s.px - a * s.py);
  d.py = cm * ry + fS * id * (a * s.px + r * s.py);
  d.pz = cm * rz + fS * s.pz * ir - h2 * vf(4.f) * a2 * s.z * ir * iS2;
  return r;
}
SI St adv(const St& s, const Dv& d, vf h) {
  St o; o.x = s.x + d.x * h; o.y = s.y + d.y * h; o.z = s.z + d.z * h;
  o.px = s.px + d.px * h; o.py = s.py + d.py * h; o.pz = s.pz + d.pz * h; return o;
}

// ---- disk --------------------------------------------------------------------
struct Ctx {
  float a, rh, risco;
  float rin, rout, hr, flare, dens, emis, tin, pT, pB, beam, gsh, dust, yarik;
  int ncell; float kcell, spiral, age0, period, contrast, samp, haze, time;
  float sky, skygsh; int disc, grid;
  float gdepth, gcell, gwidth, grmax, gtwist, gphase, gflow, gopac, gz0; float gcol[3], gcol2[3];
  float eta, resc; int maxit; bool inside;
};
SI vf lod(vf fr, vf foot) { return sat((rcp(vmax(fr * foot, 1e-6f)) - vf(1.4f)) * vf(0.6f)); }

SI vf fbm(vf u, vf v, vf w, int per, float f0, int oct, float gain, vf fr, vf foot, vi seed, vm m) {
  vf s = 0.f; float a = 1, f = f0; int p = (int)(per * f0);
  for (int i = 0; i < oct; i++) {
    vf l = lod(fr * vf(f), foot);
    if (!(m & (l > vf(0.f)))) break;
    s += vf(a) * l * pnoise(u * vf(p), v * vf(f), w * vf(f), p, seed + vi(i * 7919));
    a *= gain; f *= 2; p *= 2;
  }
  return s;
}
// tel tel (ridged) gürültü; ortalaması ~0
SI vf ridge(vf u, vf v, vf w, int per, float f0, int oct, float gain, vf fr, vf foot, vi seed, vm m) {
  vf s = 0.f, prev = 1.f; float a = 1, f = f0; int p = (int)(per * f0);
  for (int i = 0; i < oct; i++) {
    vf l = lod(fr * vf(f), foot);
    if (!(m & (l > vf(0.f)))) break;
    vf n = vf(1.f) - vabs(pnoise(u * vf(p), v * vf(f), w * vf(f), p, seed + vi(i * 6151))) * vf(2.1f);
    n = vmax(n, 0.f); n = n * n;
    s += vf(a) * l * (n - vf(0.42f)) * prev;
    prev = sat(mix(1.f, n * vf(1.7f), l));
    a *= gain; f *= 2; p *= 2;
  }
  return s;
}

// (x,y,z) noktasındaki gazın yoğunluğu, tozu ve ısı oynaması
SI void gas(const Ctx& c, vf x, vf y, vf z, vf r, vf foot, vf tdel, vm m, vf& rho, vf& du, vf& heat, vf& ka) {
  vf lr = vlog(r), Om = rcp(r * vsqrt(r) + vf(c.a));
  vf turn = vatan2(y, x) * vf(INV2PI);
  vf h = vf(c.hr) * r * vpow(r * vf(1.f / c.rin), c.flare);
  vf zn0 = z * rcp(h);
  rho = 0.f; du = 0.f; heat = 0.f; ka = 0.f;
  // period > 0: iki katman birbirine karışarak sonsuza dek döner; period = 0: tek katman, zamanla burulur
  int nl = c.period > 0 ? 2 : 1;
  for (int k = 0; k < nl; k++) {
    float w = 1, age = c.age0 + c.time, cyc = 0;
    if (nl == 2) {
      float ph = c.time / c.period + 0.5f * k; cyc = floorf(ph); float fr = ph - cyc;
      w = sinf((float)M_PI * fr); w *= w; age = c.age0 + fr * c.period;
      if (w < 1e-3f) continue;
    }
    vf u = turn - (Om * (vf(age) - tdel) + vf(c.spiral) * lr) * vf(INV2PI);
    u = u - vfloor(u);
    vi seed((int)cyc * 2 * 1299709 + k * 15485863 + 77);
    vf shear = vf(1.5f * age) * Om + vf(c.spiral);
    int P = c.ncell; float K = c.kcell;
    vf kr = vsqrt(vf(K * K) + shear * shear * vf(P * P * INV2PI * INV2PI)) * rcp(r);
    // büyük ölçekli yapı: disk yüzeyinin dalgalanması, kalınlık değişimi, kümeler
    vf wv = pnoise(u * vf(P), lr * vf(K * 0.8f), vf(3.3f), P, seed + vi(5));
    vf wz = zn0 * vf(c.hr * K * 2.2f);
    vf v = lr * vf(K) + wv * vf(0.55f);
    vf lo = fbm(u, v, wz, P, 1.f, 4, 0.60f, kr, foot, seed + vi(11), m);
    vf zn = zn0 - wv * vf(1.0f) - lo * vf(0.55f);
    vf th = vf(0.42f) + vf(0.85f) * sat(lo + vf(0.45f));
    vf q = zn * rcp(th);
    vf vert = vexp(-q * q * vf(0.72f));
    vf atm = vexp(-zn0 * zn0 * vf(0.16f)) * vf(c.haze);
    vm mm = m & ((vert + atm) > vf(2e-3f));
    if (!mm) continue;
    vf hi = ridge(u, v + lo * vf(0.30f), wz, P, 4.f, 6, 0.66f, kr, foot, seed + vi(23), mm);
    vf fine = fbm(u, v - hi * vf(0.10f), wz, P, 8.f, 5, 0.70f, kr, foot, seed + vi(31), mm);
    vf edge = vf(1.f) - smooth(c.rout * 0.34f, c.rout * 0.93f, r * vexp(lo * vf(-0.42f) - hi * vf(0.10f)));
    vf cl = smooth(-0.50f, 0.60f, lo);
    vf C(c.contrast);
    vf d = (vf(0.05f) + vf(1.35f) * cl * cl) * vexp(C * (vf(1.30f) * hi + vf(1.0f) * fine));
    // iç diskte gazın inceldiği yarıkları ışık saçmayan soğuk toz doldurur: arkadaki mercekli görüntü şerit şerit sızmasın
    ka += vf(w) * edge * vert * (vf(1.f) - smooth(0.05f, 0.95f, d)) * (vf(1.f) - smooth(c.rout * 0.32f, c.rout * 0.62f, r));
    rho += vf(w) * edge * (d * vert + atm * (vf(0.35f) + cl));
    vf ln = fbm(u, v * vf(1.0f) + vf(9.7f), wz, P, 2.f, 2, 0.60f, kr, foot, seed + vi(41), mm) - lo * vf(0.45f) + hi * vf(0.42f) - fine * vf(0.35f);
    vf lane = smooth(0.12f, 0.75f, ln);
    vf qd = (zn - vf(0.30f)) * vf(1.1f);
    du += vf(w) * edge * lane * vexp(-qd * qd);
    heat += vf(w) * (hi * vf(0.6f) + lo * vf(0.4f) + fine * vf(0.4f));
  }
}

struct Out { vf r, g, b, T, dx, dy, dz, gs; vm esc; };

SI vf cubic(vf a, vf b, vf da, vf db, vf s) {   // Hermite
  vf s2 = s * s, s3 = s2 * s;
  return a * (vf(2.f) * s3 - vf(3.f) * s2 + vf(1.f)) + b * (vf(3.f) * s2 - vf(2.f) * s3) + da * (s3 - vf(2.f) * s2 + s) + db * (s3 - s2);
}

SI vf funnel(const Ctx& c, vf r) {   // ızgaranın derinliği: zamanın yavaşlama oranının logaritması
  vf q = vmax(vf(1.f) - vf(c.rh) * rcp(vmax(r, c.rh * 1.0001f)), 1e-4f);
  return vf(c.gz0) + vf(c.gdepth * 0.5f) * vlog(q);
}

static void trace(const Ctx& c, const Tetrad& te, vf nR, vf nU, vf nF, vi seed, float pixang, bool shade, int skylev, Out& o) {
  St s; s.x = te.pos[0]; s.y = te.pos[1]; s.z = te.pos[2];
  const float (*q)[4] = te.q;
  auto low = [&](int m) { return vf(-q[0][m]) + nR * vf(q[1][m]) + nU * vf(q[2][m]) + nF * vf(q[3][m]); };
  vf pt = low(0); s.px = low(1); s.py = low(2); s.pz = low(3);
  vf Lq = s.x * s.py - s.y * s.px;
  vf a = c.a, t = 0.f, dist = 0.f;
  vf R = 0.f, G = 0.f, B = 0.f, Tr = 1.f, Tg = 1.f, Tb = 1.f;
  vm act = 0xffff, esc = 0;
  Dv k1; vf r = rhs(s, pt, a, k1);
  vf jit = rnd(seed);
  float resc = std::max(c.resc, (float)te.r * 1.5f);
  // ufkun hemen üstünde duran gözlemci için yakalama yarıçapı kameranın altında kalmalı
  vf capr = c.inside ? vf(0.03f) : vf(c.rh + std::min(0.004f * c.rh, 0.5f * ((float)te.r - c.rh)));
  vf pmax = vmax((s.px * s.px + s.py * s.py + s.pz * s.pz) * vf(900.f), vf(2500.f) * pt * pt);
  for (int it = 0; it < c.maxit && act; it++) {
    vf v2 = k1.x * k1.x + k1.y * k1.y + k1.z * k1.z;
    vf iv = rsqrt(vmax(v2, 1e-12f));
    vf L = vf(c.eta) * vmax(r - vf(0.55f * c.rh), vf(0.12f * c.rh));
    // ufka yapışan ışınlarda momentum üstel büyür: adımı momentumun değişim hızına göre de sınırla
    vf p2 = s.px * s.px + s.py * s.py + s.pz * s.pz, f2 = k1.px * k1.px + k1.py * k1.py + k1.pz * k1.pz;
    vf lim = vf(0.22f) * p2 * rsqrt(vmax(p2, 1e-12f)) * rsqrt(vmax(f2, 1e-12f));
    vf h = vmin(L * iv, lim);
    h = _mm512_maskz_mov_ps(act, h.v);
    Dv k2, k3, k4;
    vf hh = h * vf(0.5f), h6 = h * vf(1.f / 6.f);
    rhs(adv(s, k1, hh), pt, a, k2);
    rhs(adv(s, k2, hh), pt, a, k3);
    rhs(adv(s, k3, h), pt, a, k4);
    St n;
#define C4(f) (k1.f + vf(2.f) * (k2.f + k3.f) + k4.f)
    n.x = s.x + h6 * C4(x); n.y = s.y + h6 * C4(y); n.z = s.z + h6 * C4(z);
    n.px = s.px + h6 * C4(px); n.py = s.py + h6 * C4(py); n.pz = s.pz + h6 * C4(pz);
    vf dt = h6 * C4(t);
    Dv kn; vf rn = rhs(n, pt, a, kn);
    vf len = h * v2 * iv;

    if (shade && c.disc) {
      vf rmx = vmax(r, rn), rmn = vmin(r, rn);
      vf Hs = vf(c.hr * 3.3f) * rmx * vpow(rmx * vf(1.f / c.rin), c.flare);
      vf dz = n.z - s.z; dz = sel(vabs(dz) < vf(1e-7f), vf(1e-7f), dz);
      vf iz = rcp(dz), sa = (-Hs - s.z) * iz, sb = (Hs - s.z) * iz;
      vf s0 = clamp(vmin(sa, sb), 0.f, 1.f), s1 = clamp(vmax(sa, sb), 0.f, 1.f);
      vm hit = act & (rmx > vf(c.rin * 0.80f)) & (rmn < vf(c.rout)) & (s1 > s0) & (Tg > vf(0.004f));
      if (hit) {
        vf seg = (s1 - s0) * len;
        vf foot = vmax(dist * vf(pixang), 1e-4f);
        vf slope = vabs(dz) * rcp(vmax(len, 1e-9f));
        vf want = vmax(vf(c.samp * c.hr) * rmn * rcp(slope + vf(0.30f)), foot * vf(0.8f));
        int N = std::min(96, std::max(1, (int)ceilf(hmax(hit, seg * rcp(want)))));
        vf ds = (s1 - s0) * vf(1.f / N), dl = ds * len;
        vf jj = fract(jit + vf(0.61803399f * (it % 64)));
        for (int j = 0; j < N; j++) {
          if ((j & 3) == 3 && !(hit & (Tg > vf(0.004f)))) break;
          vf sp = s0 + (vf(j) + jj) * ds;
          vf X = cubic(s.x, n.x, k1.x * h, kn.x * h, sp), Y = cubic(s.y, n.y, k1.y * h, kn.y * h, sp), Z = cubic(s.z, n.z, k1.z * h, kn.z * h, sp);
          vf bb = X * X + Y * Y + Z * Z - a * a;
          vf rr = vsqrt(vf(0.5f) * (bb + vsqrt(bb * bb + vf(4.f) * a * a * Z * Z)));
          vf env = smooth(c.rin * 0.86f, c.rin * 1.22f, rr) * (vf(1.f) - smooth(c.rout * 0.92f, c.rout, rr));
          vm m = hit & (env > vf(1e-3f));
          if (!m) continue;
          vf rho, du, heat, ka;
          gas(c, X, Y, Z, rr, foot, vabs(t + dt * sp) - vf((float)te.r), m, rho, du, heat, ka);
          vf x0 = rr * vf(1.f / c.rin);
          vf r15 = rr * vsqrt(rr), Om = rcp(r15 + a);
          vf den = rr * rr * rr - vf(3.f) * rr * rr + vf(2.f) * a * r15;
          vf ut = (r15 + a) * rsqrt(vmax(den, 0.02f));
          vf g = rcp(vmax(ut * (pt + Om * Lq), 0.05f));
          vf Te = vf(c.tin) * vpow(x0, -c.pT) * vexp(heat * vf(0.22f));
          vf cr, cg, cb; bbody(Te * vpow(g, c.gsh), cr, cg, cb);
          vf I = vf(c.emis) * vpow(x0, -c.pB) * vpow(g, c.beam) * vexp(heat * vf(0.55f));
          vf sg = vf(c.dens) * env * rho * dl * rcp(vf(c.hr) * rr);
          vf sd = vf(c.dens) * env * (vf(c.dust) * du * smooth(1.05f, 2.2f, x0) + vf(c.yarik) * ka) * dl * rcp(vf(c.hr) * rr);
          sg = _mm512_maskz_mov_ps(m, sg.v); sd = _mm512_maskz_mov_ps(m, sd.v);
          vf tot = sg + sd;
          vf al = (vf(1.f) - vexp(-tot)) * sg * rcp(vmax(tot, 1e-9f));
          R += Tr * al * I * cr; G += Tg * al * I * cg; B += Tb * al * I * cb;
          Tr *= vexp(-(sg + sd * vf(0.72f))); Tg *= vexp(-(sg + sd)); Tb *= vexp(-(sg + sd * vf(1.38f)));
        }
      }
    }
    if (shade && c.grid) {
      vf F0 = funnel(c, r), F1 = funnel(c, rn);
      vf d0 = s.z - F0, d1 = n.z - F1;
      vm cr = act & _mm512_cmp_ps_mask((d0 * d1).v, _mm512_setzero_ps(), _CMP_LT_OQ) & (vmin(r, rn) < vf(c.grmax));
      if (cr) {
        // ikiye bölerek kesişimi bul
        vf lo = 0.f, hi = 1.f, X, Y, Z, rr;
        for (int j = 0; j < 9; j++) {
          vf md = (lo + hi) * vf(0.5f);
          X = cubic(s.x, n.x, k1.x * h, kn.x * h, md); Y = cubic(s.y, n.y, k1.y * h, kn.y * h, md); Z = cubic(s.z, n.z, k1.z * h, kn.z * h, md);
          vf bb = X * X + Y * Y + Z * Z - a * a;
          rr = vsqrt(vf(0.5f) * (bb + vsqrt(bb * bb + vf(4.f) * a * a * Z * Z)));
          vf dm = Z - funnel(c, rr);
          vm same = (dm * d0) > vf(0.f);
          lo = sel(same, md, lo); hi = sel(same, hi, md);
        }
        vf foot = vmax((dist + lo * len) * vf(pixang), 1e-5f);
        // yüzeye bakış açısı ayak izini uzatır
        vf dF = vf(c.gdepth * 0.5f * c.rh) * rcp(vmax(rr * (rr - vf(c.rh)), 0.02f));
        vf inr = rsqrt(vf(1.f) + dF * dF);
        vf irr = rcp(vmax(rr, 1e-3f));
        vf nx = -dF * X * irr * inr, ny = -dF * Y * irr * inr, nz = inr;
        vf cosv = vabs((k1.x * nx + k1.y * ny + k1.z * nz) * iv);
        vf ft = foot * rcp(vmax(cosv, 0.06f));
        // çerçeve sürüklenmesi: çizgiler deliğin dönüşüyle burulur, akış ızgarayı içeri çeker
        vf tw = vf(c.gtwist) * rcp(rr * rr * vmax(rr - vf(0.6f * c.rh), 0.2f)) ;
        vf ph = vatan2(Y, X) - tw * vf(8.f);
        vf ring = vlog(rr) * vf(1.f / c.gcell) + vf(c.gphase);
        int nrad = (int)lroundf(2 * (float)M_PI / c.gcell);
        vf spoke = ph * vf(INV2PI * nrad);
        auto line = [&](vf coord, vf scale, float wpx) {   // scale: 1 birim koordinat kaç M
          vf dl = vabs(fract(coord + vf(0.5f)) - vf(0.5f)) * scale;
          vf wd = vmax(vf(c.gwidth) * rr * vf(0.01f) * vf(wpx), ft * vf(0.75f));
          vf cov = vmin(vf(c.gwidth) * rr * vf(0.01f) * vf(wpx) * rcp(wd), 1.f);
          vf q2 = dl * rcp(wd);
          vf core = vexp(-q2 * q2 * vf(0.9f)) * cov;
          vf halo = vexp(-dl * rcp(vf(c.gwidth) * rr * vf(0.07f) * vf(wpx) + ft)) * vf(0.10f) * cov;
          return core + halo;
        };
        vf arc = rr * vf(c.gcell) * vsqrt(vf(1.f) + dF * dF);   // halkalar arası gerçek uzaklık
        vf per = rr * vf(2 * (float)M_PI / nrad);
        vf L1 = line(ring, arc, 1.f) + line(spoke, per, 1.f);
        vf L2 = (line(ring * vf(4.f), arc * vf(0.25f), 0.35f) + line(spoke * vf(4.f), per * vf(0.25f), 0.35f)) * vf(0.22f);
        vf fade = (vf(1.f) - smooth(c.grmax * 0.45f, c.grmax, rr));
        vf pulse = vf(1.f) + vf(1.6f) * vexp(-vabs(fract(vlog(rr) * vf(0.55f) + vf(c.gflow)) - vf(0.5f)) * vf(11.f));
        vf dep = sat(vf(-0.16f) * (Z - vf(c.gz0)));
        vf I = vf(c.grid) * (L1 + L2) * fade * pulse;
        I = _mm512_maskz_mov_ps(cr, I.v);
        vf al = _mm512_maskz_mov_ps(cr, (vf(c.gopac) * fade).v);
        R += Tr * I * mix(c.gcol[0], c.gcol2[0], dep); G += Tg * I * mix(c.gcol[1], c.gcol2[1], dep); B += Tb * I * mix(c.gcol[2], c.gcol2[2], dep);
        Tr *= vf(1.f) - al; Tg *= vf(1.f) - al; Tb *= vf(1.f) - al;
      }
    }
    s = n; k1 = kn; r = rn; t += dt; dist += len;
    vf rad = s.x * k1.x + s.y * k1.y + s.z * k1.z;
    vf pp = s.px * s.px + s.py * s.py + s.pz * s.pz;
    vm cap = (r < capr) | (pp > pmax) | (Tg < vf(0.004f));
    vm out = (r > vf(resc)) & (rad > vf(0.f)) & (vm)~cap;
    esc |= act & out;
    act &= ~(cap | out);
  }
  vf iv = rsqrt(vmax(k1.x * k1.x + k1.y * k1.y + k1.z * k1.z, 1e-12f));
  o.dx = k1.x * iv; o.dy = k1.y * iv; o.dz = k1.z * iv; o.esc = esc;
  o.gs = rcp(vmax(pt, 1e-3f));
  if (shade && esc && c.sky > 0) {
    vf r0, g0, b0; sky_sample(skylev, o.dx, o.dy, o.dz, r0, g0, b0);
    vf I = vf(c.sky) * vpow(o.gs, c.skygsh);
    r0 = _mm512_maskz_mov_ps(esc, (r0 * I).v); g0 = _mm512_maskz_mov_ps(esc, (g0 * I).v); b0 = _mm512_maskz_mov_ps(esc, (b0 * I).v);
    R += Tr * r0; G += Tg * g0; B += Tb * b0;
  }
  o.r = R; o.g = G; o.b = B;
  o.T = _mm512_maskz_mov_ps(esc, (Tg).v);
}

// ---- yıldızlar: her pikselin gökyüzünde kapladığı bükülmüş dörtgene düşen yıldızı bul -------
static void splat_stars(const Ctx& c, const double* p, const Tetrad& te, int W, int H, int x0, int y0, int x1, int y1,
                        const float* rgba, float* out, float gain) {
  int w = x1 - x0, h = y1 - y0, w1 = w + 1, h1 = h + 1;
  int ws = (w1 + 15) & ~15;
  std::vector<float> D((size_t)ws * h1 * 3); std::vector<uint8_t> ok((size_t)ws * h1); std::vector<float> gg((size_t)ws * h1);
  double tx = p[p_tanx], ty = tx * H / W;
#pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < h1; j++)
    for (int i = 0; i < ws; i += 16) {
      alignas(64) float fx[16]; for (int k = 0; k < 16; k++) fx[k] = 2.f * (x0 + i + k) / W - 1.f;
      vf X = (vf(_mm512_load_ps(fx)) + vf(p[p_shx])) * vf(tx), Y = vf((1.f - 2.f * (y0 + j) / H + p[p_shy]) * ty);
      vf n = rsqrt(X * X + Y * Y + vf(1.f)); Out o;
      trace(c, te, X * n, Y * n, n, vi(1), 0.f, false, 0, o);
      alignas(64) float a[4][16]; _mm512_store_ps(a[0], o.dx.v); _mm512_store_ps(a[1], o.dy.v); _mm512_store_ps(a[2], o.dz.v); _mm512_store_ps(a[3], o.gs.v);
      for (int k = 0; k < 16; k++) { size_t q = (size_t)j * ws + i + k; for (int e = 0; e < 3; e++) D[q * 3 + e] = a[e][k]; ok[q] = (o.esc >> k) & 1; gg[q] = a[3][k]; }
    }
  double pix = 2 * tx / W; double sig = p[p_starpsf];
  int nt = omp_get_max_threads(); int R = std::max(2, (int)ceil(3 * sig));
#pragma omp parallel num_threads(nt)
  {
    std::vector<float> acc((size_t)w * h * 3, 0.f);
#pragma omp for schedule(dynamic, 8)
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
      size_t q0 = (size_t)j * ws + i, q1 = q0 + 1, q3 = q0 + ws, q2 = q3 + 1;
      if (!(ok[q0] & ok[q1] & ok[q2] & ok[q3])) continue;
      float T = rgba[((size_t)j * w + i) * 4 + 3]; if (T < 0.01f) continue;
      const float* d[4] = {&D[q0 * 3], &D[q1 * 3], &D[q2 * 3], &D[q3 * 3]};
      float cx = 0, cy = 0, cz = 0; for (auto v : d) { cx += v[0]; cy += v[1]; cz += v[2]; }
      float il = 1.f / sqrtf(cx*cx + cy*cy + cz*cz + 1e-20f); cx *= il; cy *= il; cz *= il;
      float md = 1; for (auto v : d) md = std::min(md, v[0]*cx + v[1]*cy + v[2]*cz);
      if (md < 0.9985f) continue;                       // çok sıkışmış bölge: yıldız ışığı ihmal edilir
      float rho = sqrtf(std::max(0.f, 2 - 2 * md)) * 1.02f + 1e-6f;
      float th = acosf(std::max(-1.f, std::min(1.f, cz)));
      int ra = std::max(0, (int)((th - rho) / (float)M_PI * NR)), rb = std::min(NR - 1, (int)((th + rho) / (float)M_PI * NR));
      float e1[3], e2[3];
      if (fabsf(cz) < 0.9f) { float l = 1.f / sqrtf(cx*cx + cy*cy); e1[0] = -cy*l; e1[1] = cx*l; e1[2] = 0; } else { float l = 1.f / sqrtf(cy*cy + cz*cz); e1[0] = 0; e1[1] = -cz*l; e1[2] = cy*l; }
      e2[0] = cy*e1[2]-cz*e1[1]; e2[1] = cz*e1[0]-cx*e1[2]; e2[2] = cx*e1[1]-cy*e1[0];
      double P2[4][2];
      for (int k = 0; k < 4; k++) { double z = d[k][0]*cx + d[k][1]*cy + d[k][2]*cz; P2[k][0] = (d[k][0]*e1[0]+d[k][1]*e1[1]+d[k][2]*e1[2]) / z; P2[k][1] = (d[k][0]*e2[0]+d[k][1]*e2[1]+d[k][2]*e2[2]) / z; }
      float ph = atan2f(cy, cx) * INV2PI; if (ph < 0) ph += 1;
      for (int rr = ra; rr <= rb; rr++) {
        int nc = ROWCOL[rr]; float st = sinf((rr + 0.5f) * (float)M_PI / NR);
        float dph = (th < 0.02f || th > 3.12f) ? 1.f : rho * INV2PI / std::max(st - 0.004f, 0.002f);
        int ca, cb; if (dph > 0.5f) { ca = 0; cb = nc - 1; } else { ca = (int)floorf((ph - dph) * nc); cb = (int)floorf((ph + dph) * nc); if (cb - ca >= nc) { ca = 0; cb = nc - 1; } }
        for (int cc = ca; cc <= cb; cc++) {
          int b = ROWOFF[rr] + ((cc % nc) + nc) % nc;
          for (int k = BIN0[b]; k < BIN0[b + 1]; k++) {
            const Star& S = STARS[k];
            double z = S.x*cx + S.y*cy + S.z*cz; if (z < md - 1e-6) continue;
            double sx = (S.x*e1[0]+S.y*e1[1]+S.z*e1[2]) / z, sy = (S.x*e2[0]+S.y*e2[1]+S.z*e2[2]) / z;
            static const int tri[2][3] = {{0, 1, 2}, {0, 2, 3}}; static const double PX[4][2] = {{0,0},{1,0},{1,1},{0,1}};
            for (int t = 0; t < 2; t++) {
              const double *A = P2[tri[t][0]], *B = P2[tri[t][1]], *C = P2[tri[t][2]];
              double de = (B[0]-A[0])*(C[1]-A[1]) - (B[1]-A[1])*(C[0]-A[0]); if (fabs(de) < 1e-18) continue;
              double u = ((sx-A[0])*(C[1]-A[1]) - (sy-A[1])*(C[0]-A[0])) / de, v = ((B[0]-A[0])*(sy-A[1]) - (B[1]-A[1])*(sx-A[0])) / de;
              if (u < 0 || v < 0 || u + v >= 1) continue;
              double X = 0, Y = 0; double bc[3] = {1 - u - v, u, v};
              for (int m = 0; m < 3; m++) { X += bc[m] * PX[tri[t][m]][0]; Y += bc[m] * PX[tri[t][m]][1]; }
              double mu = std::min(60.0, pix * pix / fabs(de));      // büyütme
              double g = gg[q0], F = S.f * mu * gain * T * std::min(30.0, pow(g, (double)c.skygsh)) ;
              double fx = i + X - 0.5, fy = j + Y - 0.5; int ix = (int)lround(fx), iy = (int)lround(fy);
              double N = 0; float ker[21][21];
              for (int yy = -R; yy <= R; yy++) for (int xx = -R; xx <= R; xx++) { double dx = ix + xx - fx, dy = iy + yy - fy; ker[yy+R][xx+R] = exp(-(dx*dx + dy*dy) / (2*sig*sig)); N += ker[yy+R][xx+R]; }
              for (int yy = -R; yy <= R; yy++) for (int xx = -R; xx <= R; xx++) {
                int ax = ix + xx, ay = iy + yy; if (ax < 0 || ay < 0 || ax >= w || ay >= h) continue;
                float f = F * ker[yy+R][xx+R] / N; float* o = &acc[((size_t)ay * w + ax) * 3];
                o[0] += f * S.r; o[1] += f * S.g; o[2] += f * S.b;
              }
              break;
            }
          }
        }
      }
    }
#pragma omp critical
    for (size_t k = 0; k < (size_t)w * h; k++) for (int e = 0; e < 3; e++) out[k * 4 + e] += acc[k * 3 + e];
  }
}

extern "C" int zifir_nparam() { return p_count; }
extern "C" double zifir_isco(double a) {
  double z1 = 1 + cbrt(1 - a*a) * (cbrt(1 + a) + cbrt(1 - a)), z2 = sqrt(3*a*a + z1*z1);
  return 3 + z2 - sqrt((3 - z1) * (3 + z1 + 2*z2));
}

// out: (y1-y0) x (x1-x0) x 4 float; doğrusal RGB + gökyüzüne ulaşan geçirgenlik
extern "C" int zifir_render(const double* p, float* out) {
  if (!READY) zifir_init(420000);
  _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);
  Ctx c; memset(&c, 0, sizeof c);
#define F(n) c.n = (float)p[p_##n]
  c.a = p[p_spin]; c.rh = 1 + sqrt(1 - p[p_spin] * p[p_spin]);
  F(rin); F(rout); F(hr); F(flare); F(dens); F(emis); F(tin); F(pT); F(pB); F(beam); F(gsh); F(dust); F(yarik);
  F(kcell); F(spiral); F(age0); F(period); F(contrast); F(samp); F(haze); F(sky); F(skygsh);
  F(gdepth); F(gcell); F(gwidth); F(grmax); F(gtwist); F(gphase); F(gflow); F(gopac); F(gz0); F(eta); F(resc);
  c.ncell = (int)p[p_ncell]; c.disc = p[p_disc] > 0; c.grid = p[p_grid] > 0; c.maxit = (int)p[p_maxit];
  for (int k = 0; k < 3; k++) { c.gcol[k] = p[p_gcol + k] * p[p_grid]; c.gcol2[k] = p[p_gcol2 + k] * p[p_grid]; }
  int W = p[p_w], H = p[p_h], S = p[p_spp], x0 = p[p_x0], y0 = p[p_y0], x1 = p[p_x1], y1 = p[p_y1], proj = p[p_proj];
  int w = x1 - x0, h = y1 - y0; int seed = (int)p[p_seed];
  const bool yildiz_ek = S < 1; if (yildiz_ek) S = 1;     // örnek 0: 'out' içindeki hazır görüntünün üstüne yalnızca yıldızları bas
  std::vector<Tetrad> te(S); std::vector<float> tm(S);
  auto mk = [&](double f) {
    double pos[3], ax[9], vel[3];
    for (int i = 0; i < 3; i++) pos[i] = p[p_pos0+i] + f * (p[p_pos1+i] - p[p_pos0+i]);
    for (int i = 0; i < 9; i++) ax[i] = p[p_ax0+i] + f * (p[p_ax1+i] - p[p_ax0+i]);
    for (int i = 0; i < 3; i++) vel[i] = p[p_vel0+i] + f * (p[p_vel1+i] - p[p_vel0+i]);
    return make_tetrad(pos, ax, p[p_fall0] + f * (p[p_fall1] - p[p_fall0]), vel, c.a);
  };
  for (int s = 0; s < S; s++) { double f = (s + 0.5) / S; te[s] = mk(f); tm[s] = p[p_time0] + f * (p[p_time1] - p[p_time0]); }
  c.inside = te[0].r < c.rh * 1.02;
  // zaman sayıları büyümesin diye ışığın kameraya varış gecikmesini çıkar
  float tx = p[p_tanx], ty = tx * H / W, pixang = proj ? (float)M_PI / H : 2 * tx / W;
  int lev = 0; { double px = proj ? 2 * M_PI / W : 2 * tx / W; double tex = 2 * M_PI / SKY[0].w; while (lev + 1 < (int)SKY.size() && tex * (1 << (lev + 1)) < px * 1.5) lev++; }
  if (!yildiz_ek) {
  memset(out, 0, sizeof(float) * 4 * (size_t)w * h);
  // 4x4'lük bloklar 16'lı paketler hâlinde izlenir; keskin geçişli bloklar ikinci turda ek örnek alır
  int bw = (w + 3) / 4, bh = (h + 3) / 4, extra = (int)p[p_adapt];
  // aşırı parlak bir yüzeyin karanlığa bakan kenarı doğrusal ortalamada tırtıklı kalır; örnekler geri alınabilir bir eğriyle (c / (1 + enb/K)) sıkıştırılıp toplanır
  const float ys = p[p_yumusak] > 0 ? 1.f / (float)p[p_yumusak] : 0.f;
  auto geri = [ys](const float* q, float n, float* o) { float r = q[0] / n, g = q[1] / n, b = q[2] / n, k = 1.f / std::max(1e-4f, 1.f - ys * std::max(r, std::max(g, b))); o[0] = r * k; o[1] = g * k; o[2] = b * k; };
  std::vector<float> buf((size_t)bw * bh * 64, 0.f); std::vector<int> cnt((size_t)bw * bh, 0);
  auto pass = [&](const std::vector<int>& list, int s0, int s1, int ST) {
#pragma omp parallel
    {
      _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON); _MM_SET_DENORMALS_ZERO_MODE(_MM_DENORMALS_ZERO_ON);
      Ctx cc = c;
#pragma omp for schedule(dynamic, 8)
      for (int li = 0; li < (int)list.size(); li++) {
        int id = list[li], bx = (id % bw) * 4, by = (id / bw) * 4; float* acc = &buf[(size_t)id * 64];
        for (int s = s0; s < s1; s++) {
          alignas(64) float fx[16], fy[16]; alignas(64) int sd[16];
          for (int k = 0; k < 16; k++) {
            int X = x0 + bx + (k & 3), Y = y0 + by + (k >> 2);
            uint32_t hh = (uint32_t)X * 73856093u ^ (uint32_t)Y * 19349663u ^ (uint32_t)seed * 83492791u; hh ^= hh >> 15; hh *= 0x2c1b3c6du; hh ^= hh >> 12; hh *= 0x297a2d39u; hh ^= hh >> 15;
            float r1 = (hh & 0xffff) / 65536.f, r2 = (hh >> 16) / 65536.f;
            float j1 = r1 + s * 0.7548776662f, j2 = r2 + s * 0.5698402910f; j1 -= floorf(j1); j2 -= floorf(j2);
            auto tent = [](float u) { return u < 0.5f ? sqrtf(2 * u) - 1 : 1 - sqrtf(2 - 2 * u); };
            fx[k] = X + (ST > 1 ? 0.5f + 0.85f * tent(j1) : 0.5f); fy[k] = Y + (ST > 1 ? 0.5f + 0.85f * tent(j2) : 0.5f);
            sd[k] = (int)(hh + s * 2654435761u);
          }
          vf X = _mm512_load_ps(fx), Y = _mm512_load_ps(fy), nR, nU, nF;
          if (proj == 0) {
            vf A = (X * vf(2.f / W) - vf(1.f) + vf(p[p_shx])) * vf(tx), B = (vf(1.f) - Y * vf(2.f / H) + vf(p[p_shy])) * vf(ty);
            vf n = rsqrt(A * A + B * B + vf(1.f)); nR = A * n; nU = B * n; nF = n;
          } else {   // Blender'ın eşdikdörtgen düzeni; eksenler x, y, z
            alignas(64) float a1[16], a2[16], a3[16];
            for (int k = 0; k < 16; k++) { float ph = -(fx[k] / W - 0.5f) * 2 * (float)M_PI, th = (0.5f - fy[k] / H) * (float)M_PI; a1[k] = cosf(th) * cosf(ph); a2[k] = cosf(th) * sinf(ph); a3[k] = sinf(th); }
            nR = _mm512_load_ps(a1); nU = _mm512_load_ps(a2); nF = _mm512_load_ps(a3);
          }
          int ti = s % S; cc.time = tm[ti];
          Out o; trace(cc, te[ti], nR, nU, nF, vi(_mm512_load_si512(sd)), pixang, true, lev, o);
          alignas(64) float q[4][16]; _mm512_store_ps(q[0], o.r.v); _mm512_store_ps(q[1], o.g.v); _mm512_store_ps(q[2], o.b.v); _mm512_store_ps(q[3], o.T.v);
          for (int k = 0; k < 16; k++) { float v[4]; for (int e = 0; e < 4; e++) { v[e] = q[e][k]; if (!(v[e] < 1e6f)) v[e] = 0; } float sk = 1.f / (1.f + ys * std::max(v[0], std::max(v[1], v[2]))); for (int e = 0; e < 3; e++) acc[k * 4 + e] += v[e] * sk; acc[k * 4 + 3] += v[3]; }
        }
        cnt[id] += s1 - s0;
      }
    }
  };
  std::vector<int> all(bw * bh); for (int i = 0; i < bw * bh; i++) all[i] = i;
  pass(all, 0, S, S);
  if (extra > 0) {
    std::vector<float> lum((size_t)bw * 4 * bh * 4); int LW = bw * 4, LH = bh * 4;
    // ince ayrıntı (ikinci türev) eşiği aşan bloklar; ilk tur kenarlar, ikinci tur pikselden ince ışık halkası
    auto sec = [&](const std::vector<int>& L, float th) {
      std::vector<int> hard;
#pragma omp parallel for
      for (int id = 0; id < bw * bh; id++) for (int k = 0; k < 16; k++) { float q[3]; geri(&buf[(size_t)id * 64 + k * 4], cnt[id], q); lum[(size_t)((id / bw) * 4 + (k >> 2)) * LW + (id % bw) * 4 + (k & 3)] = 0.3f * q[0] + 0.59f * q[1] + 0.11f * q[2]; }
      for (int id : L) {
        float worst = 0; int X = (id % bw) * 4, Y = (id / bw) * 4;
        for (int y = std::max(1, Y); y < std::min(LH - 1, Y + 4); y++) for (int x = std::max(1, X); x < std::min(LW - 1, X + 4); x++) {
          size_t q = (size_t)y * LW + x; float c0 = lum[q], l = lum[q-1], r = lum[q+1], u = lum[q-LW], d = lum[q+LW];
          float e = std::max(fabsf(l + r - 2 * c0), fabsf(u + d - 2 * c0)) / (0.12f + c0 + 0.25f * (l + r + u + d));
          worst = std::max(worst, e);
        }
        if (worst > th) hard.push_back(id);
      }
      return hard;
    };
    std::vector<int> h1 = sec(all, 0.16f); if (h1.size()) pass(h1, S, S + extra, S + extra);
    std::vector<int> h2 = sec(h1, 0.50f); if (h2.size()) pass(h2, S + extra, S + 4 * extra, S + 4 * extra);
  }
#pragma omp parallel for
  for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
    int id = (j / 4) * bw + i / 4; const float* q = &buf[(size_t)id * 64 + ((j & 3) * 4 + (i & 3)) * 4];
    float* o = &out[((size_t)j * w + i) * 4]; geri(q, cnt[id], o); o[3] = q[3] / cnt[id];
  }
  }
  if (p[p_stars] > 0 && proj == 0) {
    std::vector<float> tr(out, out + (size_t)w * h * 4);
    splat_stars(c, p, mk(0.5), W, H, x0, y0, x1, y1, tr.data(), out, (float)p[p_stars]);
  }
  return 0;
}

// Doğrusal RGBA görüntüyü Mitchell–Catmull arası yumuşak bikübik süzgeçle büyütür (parlak noktalar taşmasın diye log uzayında)
extern "C" void zifir_buyut(const float* in, int w0, int h0, float* out, int w, int h) {
  auto agir = [](float t, float* a) {   // B = .15, C = .45
    const float B = .15f, C = .45f; for (int k = 0; k < 4; k++) { float x = fabsf(t - (k - 1)); a[k] = (x < 1 ? ((12 - 9*B - 6*C)*x*x*x + (-18 + 12*B + 6*C)*x*x + (6 - 2*B)) : ((-B - 6*C)*x*x*x + (6*B + 30*C)*x*x + (-12*B - 48*C)*x + (8*B + 24*C))) / 6; } };
  std::vector<float> L((size_t)w0 * h0 * 4), M((size_t)w * h0 * 4);
#pragma omp parallel for
  for (int j = 0; j < h0; j++) for (int i = 0; i < w0; i++) { const float* q = in + ((size_t)j * w0 + i) * 4; float* o = &L[((size_t)j * w0 + i) * 4]; for (int e = 0; e < 3; e++) o[e] = log1pf(std::max(q[e], 0.f) * 4); o[3] = q[3]; }
#pragma omp parallel for
  for (int j = 0; j < h0; j++) for (int i = 0; i < w; i++) {
    float x = (i + .5f) * w0 / w - .5f; int a = (int)floorf(x); float g[4]; agir(x - a, g); float* o = &M[((size_t)j * w + i) * 4]; o[0] = o[1] = o[2] = o[3] = 0;
    for (int k = 0; k < 4; k++) { int c = std::min(std::max(a + k - 1, 0), w0 - 1); const float* q = &L[((size_t)j * w0 + c) * 4]; for (int e = 0; e < 4; e++) o[e] += g[k] * q[e]; }
  }
#pragma omp parallel for
  for (int j = 0; j < h; j++) {
    float y = (j + .5f) * h0 / h - .5f; int a = (int)floorf(y); float g[4]; agir(y - a, g);
    for (int i = 0; i < w; i++) { float o[4] = {0, 0, 0, 0}; for (int k = 0; k < 4; k++) { int c = std::min(std::max(a + k - 1, 0), h0 - 1); const float* q = &M[((size_t)c * w + i) * 4]; for (int e = 0; e < 4; e++) o[e] += g[k] * q[e]; }
      float* r = out + ((size_t)j * w + i) * 4; for (int e = 0; e < 3; e++) r[e] = std::max(expm1f(o[e]) * .25f, 0.f); r[3] = std::min(std::max(o[3], 0.f), 1.f); }
  }
}
