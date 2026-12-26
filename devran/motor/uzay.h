// Uzay: kara cisim renkleri, gökyüzü (Samanyolu haritası + yıldız dizini) ve Kerr geometrisi.
// Yelkovan'daki Zifir motorundan alındı; renk tablosunda abartı kaldırıldı.
#pragma once
#include "simd.h"
#include <omp.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>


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
    double k = 1.0;                     // kara cismin kendi rengi; abartı yok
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
extern "C" void dv_gok(const float* rgb, int w, int h) { SKY.clear(); Mip m; m.w = w; m.h = h; m.d.assign(rgb, rgb + (size_t)w * h * 3); SKY.push_back(std::move(m)); mip_kur(); }
extern "C" void dv_gal(double* o) { gal_basis(o, o + 3, o + 6); }
// Çok ölçekli gürültü; tur 0: bulut, 1: sırt (ipliksi). p: n adet x, y, z
extern "C" void dv_gurultu(const float* p, long n, int oct, float kazanc, float kat, int tur, int seed, float* out) {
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
extern "C" void dv_yildiz_ekle(const float* q, int n) {   // n x (x, y, z, akı, r, g, b)
  std::vector<Star> s(STARS); s.reserve(s.size() + n); for (int i = 0; i < n; i++, q += 7) s.push_back({q[0], q[1], q[2], q[3], q[4], q[5], q[6]}); dizinle(s);
}
extern "C" void dv_init(int nstar) {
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
// fall: 0 = asılı duran gözlemci, 1 = serbest düşen (Kerr-Schild) gözlemci, 1..2 = durandan sonsuzdan bırakılmışa; vel: buna göre ek hız (c birimi)
static Tetrad make_tetrad(const double pos[3], const double ax[9], double fall, const double vel[3], double a) {
  Tetrad T; double g[4][4]; memcpy(T.pos, pos, 24); metric(pos, a, g, &T.r);
  double x = pos[0], y = pos[1], z = pos[2], r = T.r;
  double f = 2 * r / (r*r + a*a*z*z/(r*r)), id = 1 / (r*r + a*a);
  double k[3] = {(r*x + a*y) * id, (r*y - a*x) * id, z / r}, al = 1 / sqrt(1 + f);
  double un[4] = {al * (1 + f), -al * f * k[0], -al * f * k[1], -al * f * k[2]}, u[4];
  // Asılı duran gözlemci: sabit r'de kalır, uzayın dönüşüyle sürüklenir (açısal momentumu sıfır). Durağan gözlemcinin tersine olay ufkuna kadar vardır.
  double us[4] = {0, 0, 0, 0}, ph[4] = {0, -y, x, 0}, tt[4] = {1, 0, 0, 0}, gpp = dotg(g, ph, ph), om = gpp > 1e-9 ? -dotg(g, tt, ph) / gpp : 0, nn = 0;
  for (int i = 0; i < 4; i++) us[i] = tt[i] + om * ph[i];
  nn = -dotg(g, us, us);
  if (nn > 1e-9) for (int i = 0; i < 4; i++) us[i] /= sqrt(nn); else fall = std::max(fall, 1.);       // durulamayan bölge
  { double w = std::min(fall, 1.); for (int i = 0; i < 4; i++) u[i] = (1 - w) * us[i] + w * un[i]; }
  if (fall > 1.) {       // 1..2: duran gözlemciden, sonsuzdan bırakılmış dönmeyen gözlemciye (E = 1, L = 0); ikincisi olay ufkunun içinde de tanımlı
    double w = nn > 1e-9 ? std::min(fall - 1., 1.) : 1., S = r*r + a*a*z*z/(r*r), gr[3] = {x * r / S, y * r / S, z * (r*r + a*a) / (r * S)}, gn = sqrt(gr[0]*gr[0] + gr[1]*gr[1] + gr[2]*gr[2]), kr = k[0]*gr[0] + k[1]*gr[1] + k[2]*gr[2], sf = sqrt(f), P = -sf / (gn + sf * kr), lp = 1 + P * kr;
    double ue[4] = {1 + f * lp, 0, 0, 0}; for (int i = 0; i < 3; i++) ue[i + 1] = P * gr[i] - f * k[i] * lp;
    if (w < 1) { double e0 = acosh(std::max(1 / sqrt(nn), 1.0001)); for (int i = 0; i < 4; i++) u[i] = (sinh(e0 * (1 - w)) * us[i] + sinh(e0 * w) * ue[i]) / sinh(e0); }      // hız (rapidite) düzgün değişir
    else for (int i = 0; i < 4; i++) u[i] = ue[i];
  }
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
