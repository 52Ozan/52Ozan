// DEVRAN'ın kara delik motoru.
//
// Kameradan çıkan her ışın dönen (Kerr) bir kara deliğin uzay-zamanında, Hamilton denklemleriyle geriye doğru izlenir.
// Yol boyunca disk.h'nin ürettiği hacimsel gaz örneklenir: ısıl ışıma, tozun saçtığı iç ışık, renkli soğurma.
// Kaçan ışınlar bükülmüş yönleriyle yıldızlara gider. Birimler: G = c = M = 1.
#include "uzay.h"
#include "disk.h"
#include "gemi.h"
#include "derinlik.h"

enum {
#define P(n, c) p_##n, p_##n##_last = p_##n + (c) - 1,
#include "params.def"
#undef P
  p_count
};

// ---- pişmiş disk ------------------------------------------------------------------
static const float GAZT = 5.f, TOZT = 2.f;          // 8 bitlik kodun tavanları
static const int NMIP = 4;
struct Duzey {                                      // bir harita ve küçültülmüş kopyaları, tek dizide
  std::vector<uint32_t> d; int nw = 0; float u0 = 0, u1 = 1, v0 = 0, v1 = 1, wm = 3; bool tam = true, var = false;
  int nm = 0; alignas(64) int nu[16], nv[16], of[16];
};
static DiskAyar DA; static Duzey GENEL, YAKIN;

static void duzey_kur(Duzey& L, const Hacim& H, int nmip) {
  L.nw = H.nw; L.u0 = H.u0; L.u1 = H.u1; L.v0 = H.v0; L.v1 = H.v1; L.wm = H.wm; L.tam = H.tam; L.nm = nmip; memset(L.nu, 0, 64); memset(L.nv, 0, 64); memset(L.of, 0, 64);
  size_t top = 0; int nu = H.nu, nv = H.nv; for (int m = 0; m < nmip; m++) { L.nu[m] = nu; L.nv[m] = nv; L.of[m] = (int)top; top += (size_t)nu * nv * H.nw; nu /= 2; nv /= 2; }
  L.d.resize(top); memcpy(L.d.data(), H.d.data(), H.d.size() * 4);
  for (int m = 1; m < nmip; m++) {
    const uint32_t* a = L.d.data() + L.of[m - 1]; uint32_t* b = L.d.data() + L.of[m]; int au = L.nu[m - 1], bu = L.nu[m], bv = L.nv[m], nw = L.nw;
#pragma omp parallel for
    for (int j = 0; j < bv; j++) for (int i = 0; i < bu; i++) for (int k = 0; k < nw; k++) {
      const uint32_t q[4] = {a[((size_t)(2*j) * au + 2*i) * nw + k], a[((size_t)(2*j) * au + 2*i + 1) * nw + k], a[((size_t)(2*j+1) * au + 2*i) * nw + k], a[((size_t)(2*j+1) * au + 2*i + 1) * nw + k]};
      float s[4] = {0, 0, 0, 0}; for (int e = 0; e < 4; e++) { float g = (q[e] & 255), t = (q[e] >> 8) & 255, h = (q[e] >> 16) & 255, l = q[e] >> 24; s[0] += g * g; s[1] += t * t; s[2] += h; s[3] += l * l; }
      b[((size_t)j * bu + i) * nw + k] = (uint32_t)(sqrtf(s[0] * .25f) + .5f) | (uint32_t)(sqrtf(s[1] * .25f) + .5f) << 8 | (uint32_t)(s[2] * .25f + .5f) << 16 | (uint32_t)(sqrtf(s[3] * .25f) + .5f) << 24;
    }
  }
  L.var = true;
}
extern "C" void dv_disk(const double* a, int nu, int nv, int nw, int adim) {   // bütün disk
  DA.spin = a[0]; DA.rin = a[1]; DA.rout = a[2]; DA.hr = a[3]; DA.flare = a[4]; DA.yas = a[5]; DA.gird = a[6]; DA.bukum = a[7]; DA.karsit = a[8]; DA.toz = a[9]; DA.tohum = (int)a[10];
  Hacim H; H.nu = nu; H.nv = nv; H.nw = nw; H.v0 = logf(DA.rin * 0.62f); H.v1 = logf(DA.rout * 1.12f); H.wm = 2.9f; H.tam = true;
  pisir(DA, H, adim, NGIR, GAZT, TOZT); isikla(DA, H, (float)a[11], (float)a[12], GAZT, TOZT, nullptr); duzey_kur(GENEL, H, NMIP); YAKIN.var = false;
}
// Kameranın alçaktan geçtiği bölge için ince örgü. fi0, fi1: tur (t = 0'daki gaz açısı), r0, r1: M
extern "C" void dv_yakin(double fi0, double fi1, double r0, double r1, int nu, int nv, int nw, int adim, double kg, double kt) {
  Hacim G; G.nu = GENEL.nu[0]; G.nv = GENEL.nv[0]; G.nw = GENEL.nw; G.u0 = GENEL.u0; G.u1 = GENEL.u1; G.v0 = GENEL.v0; G.v1 = GENEL.v1; G.wm = GENEL.wm; G.d.assign(GENEL.d.begin(), GENEL.d.begin() + (size_t)G.nu * G.nv * G.nw);
  Hacim H; H.nu = nu; H.nv = nv; H.nw = nw; H.u0 = fi0; H.u1 = fi1; H.v0 = logf(r0); H.v1 = logf(r1); H.wm = 2.9f; H.tam = false;
  pisir(DA, H, adim, NGIR, GAZT, TOZT); isikla(DA, H, (float)kg, (float)kt, GAZT, TOZT, &G); duzey_kur(YAKIN, H, 3);
}
extern "C" void dv_yakin_kapat() { YAKIN.var = false; YAKIN.d.clear(); YAKIN.d.shrink_to_fit(); }
extern "C" long dv_disk_kaydet(void* o) { if (o) memcpy(o, GENEL.d.data(), GENEL.d.size() * 4); return (long)GENEL.d.size() * 4; }
extern "C" void dv_disk_yukle(const double* a, const void* o, int nu, int nv, int nw) {
  DA.spin = a[0]; DA.rin = a[1]; DA.rout = a[2]; DA.hr = a[3]; DA.flare = a[4]; DA.yas = a[5]; DA.gird = a[6]; DA.bukum = a[7]; DA.karsit = a[8]; DA.toz = a[9]; DA.tohum = (int)a[10];
  Duzey& L = GENEL; L.nw = nw; L.u0 = 0; L.u1 = 1; L.v0 = logf(DA.rin * 0.62f); L.v1 = logf(DA.rout * 1.12f); L.wm = 2.9f; L.tam = true; L.nm = NMIP; memset(L.nu, 0, 64); memset(L.nv, 0, 64); memset(L.of, 0, 64);
  size_t top = 0; for (int m = 0; m < NMIP; m++) { L.nu[m] = nu; L.nv[m] = nv; L.of[m] = (int)top; top += (size_t)nu * nv * nw; nu /= 2; nv /= 2; }
  L.d.resize(top); memcpy(L.d.data(), o, top * 4); L.var = true; YAKIN.var = false;
}

// üç doğrusal örnek. u: tur [0,1), foot: pikselin gazdaki izi (M), rr: yarıçap
SI vm ornek(const Duzey& L, vf u, vf v, vf w, vf foot, vf rr, vf zar, vm m, vf o[4]) {
  vf su = (u - vf(L.u0)); if (!L.tam) su = su - vfloor(su);
  su = su * vf(1.f / (L.u1 - L.u0)); vf sv = (v - vf(L.v0)) * vf(1.f / (L.v1 - L.v0)), sw = (w + vf(L.wm)) * vf((L.nw - 1) / (2 * L.wm));
  m &= (sv > vf(0.f)) & (sv < vf(1.f)) & (sw > vf(0.f)) & (sw < vf(L.nw - 1.001f)); if (!L.tam) { vf e = vmin(vmin(su, vf(1.f) - su), vmin(sv, vf(1.f) - sv)) * vf(1.f / 0.10f); m &= e > fract(zar * vf(7.31f) + vf(0.37f)); }
  if (!m) return m;
  vf tex = vmax(rr * vf((L.v1 - L.v0) / L.nv[0]), rr * vf(TAU * (L.u1 - L.u0) / L.nu[0]) * vf(0.7f));
  vf lv = clamp(vmax(vlog2(vmax(foot * rcp(tex), 1e-3f)), vf(1.2f) * (vf(1.f) - smooth(DA.rin * 1.10f, DA.rin * 1.50f, rr))) + zar - vf(0.35f), 0.f, L.nm - 1.f); __m512i li = _mm512_cvttps_epi32(lv.v);
  __m512i NU = _mm512_permutexvar_epi32(li, _mm512_load_si512(L.nu)), NV = _mm512_permutexvar_epi32(li, _mm512_load_si512(L.nv)), OF = _mm512_permutexvar_epi32(li, _mm512_load_si512(L.of));
  vf fu = su * vf(_mm512_cvtepi32_ps(NU)) - vf(0.5f), fv = clamp(sv * vf(_mm512_cvtepi32_ps(NV)) - vf(0.5f), 0.f, vf(_mm512_cvtepi32_ps(NV)) - vf(1.001f));
  vf bu = vfloor(fu), bv = vfloor(fv), bw = vfloor(sw), a = fu - bu, b = fv - bv, c = sw - bw;
  __m512i one = _mm512_set1_epi32(1), iu = _mm512_cvtps_epi32(bu.v), iv = _mm512_cvtps_epi32(bv.v), iw = _mm512_cvtps_epi32(bw.v), iu1 = _mm512_add_epi32(iu, one);
  __m512i zero = _mm512_setzero_si512();
  if (L.tam) { iu = _mm512_mask_add_epi32(iu, _mm512_cmplt_epi32_mask(iu, zero), iu, NU); iu1 = _mm512_mask_sub_epi32(iu1, _mm512_cmpge_epi32_mask(iu1, NU), iu1, NU); iu = _mm512_mask_sub_epi32(iu, _mm512_cmpge_epi32_mask(iu, NU), iu, NU); }
  else { iu = _mm512_max_epi32(iu, zero); iu1 = _mm512_min_epi32(_mm512_max_epi32(iu1, zero), _mm512_sub_epi32(NU, one)); }
  __m512i iv1 = _mm512_min_epi32(_mm512_add_epi32(iv, one), _mm512_sub_epi32(NV, one)), W = _mm512_set1_epi32(L.nw);
  auto K = [&](__m512i q, __m512i p) { return _mm512_add_epi32(_mm512_add_epi32(_mm512_mullo_epi32(_mm512_add_epi32(_mm512_mullo_epi32(q, NU), p), W), iw), OF); };
  __m512i i00 = K(iv, iu), i10 = K(iv, iu1), i01 = K(iv1, iu), i11 = K(iv1, iu1); const int* D = (const int*)L.d.data();
  vf w00 = (vf(1.f) - a) * (vf(1.f) - b), w10 = a * (vf(1.f) - b), w01 = (vf(1.f) - a) * b, w11 = a * b, c1 = vf(1.f) - c;
  vf s0 = 0.f, s1 = 0.f, s2 = 0.f, s3 = 0.f; __m512i FF = _mm512_set1_epi32(255);
  auto T = [&](__m512i ix, vf g) {
    __m512i t = _mm512_mask_i32gather_epi32(zero, m, ix, D, 4);
    s0 = fmadd(g, vf(_mm512_cvtepi32_ps(_mm512_and_si512(t, FF))), s0); s1 = fmadd(g, vf(_mm512_cvtepi32_ps(_mm512_and_si512(_mm512_srli_epi32(t, 8), FF))), s1);
    s2 = fmadd(g, vf(_mm512_cvtepi32_ps(_mm512_and_si512(_mm512_srli_epi32(t, 16), FF))), s2); s3 = fmadd(g, vf(_mm512_cvtepi32_ps(_mm512_srli_epi32(t, 24))), s3);
  };
  T(i00, w00 * c1); T(i10, w10 * c1); T(i01, w01 * c1); T(i11, w11 * c1);
  T(_mm512_add_epi32(i00, one), w00 * c); T(_mm512_add_epi32(i10, one), w10 * c); T(_mm512_add_epi32(i01, one), w01 * c); T(_mm512_add_epi32(i11, one), w11 * c);
  const vf n(1.f / 255.f); s0 = s0 * n; s1 = s1 * n; s2 = s2 * n; s3 = s3 * n;
  o[0] = s0 * s0 * vf(GAZT); o[1] = s1 * s1 * vf(TOZT); o[2] = s2 * vf(2.f) - vf(1.f); o[3] = s3 * s3; return m;
}

// İç bölgede hız farkı her düzensizliği ince uzun şeritlere çeker: yakın bakışta görünen, çembere neredeyse paralel çizgiler
SI vf serit_doku(vf u, vf lr, vf w, vf rr, vf foot, vm m) {
  vf n = 0.f, ph = u * vf(TAU) + vf(7.f) * lr; float a = 1.f, P = 14, en = 0.050f;                  // en: şeridin ln r cinsinden genişliği
  for (int k = 0; k < 7; k++) {
    vf l = sat(rr * vf(en) * rcp(foot) * vf(0.40f) - vf(0.5f)); if (!(m & (l > vf(0.f)))) break;
    int Pi = (int)P; vf x = ph * vf(Pi / TAU); x = x - vfloor(x * vf(1.f / Pi)) * vf((float)Pi);
    n += vf(a) * l * pnoise(x, lr * vf(1.f / en), w * vf(0.16f), Pi, vi(7001 + k * 613)); P *= 1.7f; en *= 0.54f; a *= 0.86f;
  }
  return n;
}

// Haritanın çözemediği ölçekler: burulmuş, tel tel gürültü. n: yoğunluk oynaması, gl: deliğe dönük yüz / arka yüz farkı
SI void ince_doku(vf u, vf lr, vf w, vf rr, vf foot, float tex0, vm m, vf& n, vf& gl) {
  n = 0.f; gl = 0.f; const float SB = 5.5f; float P = 1536, a = 1.f; vf ph = u * vf(TAU);
  for (int i = 0; i < 4; i++) {
    vf cell = rr * vf(TAU / P / SB), l = sat(cell * rcp(foot) * vf(0.45f) - vf(0.6f)) * sat(vf(1.6f) - cell * vf(1.f / (tex0 * 3.f)) + vf(i > 0 ? 9.f : 0.f)); if (!(m & (l > vf(0.f)))) break;
    vf x = (ph + vf(SB) * lr) * vf(P / TAU), y = lr * vf(P / TAU), z = w * vf(P / TAU * 0.055f); x = x - vfloor(x * vf(1.f / P)) * vf(P);
    vf q = pnoise(x, y, z, (int)P, vi(4001 + i * 977)), q2 = pnoise(x - vfloor((x - vf(0.30f)) * vf(1.f / P)) * vf(P) - vf(0.30f), y - vf(0.11f), z + vf(0.10f), (int)P, vi(4001 + i * 977));
    n += vf(a) * l * (vf(0.42f) - vabs(q) * vf(1.9f)) ; gl += vf(a) * l * (vabs(q2) - vabs(q)) ; P *= 2; a *= 0.74f;
  }
}

struct Ctx {
  float a, rh; float dens, emis, tin, pT, pB, beam, gsh, sac, sacT, tozk, orta, gazsac, haze, hazeT, hazeh, samp, gecik, ince, serit, time;
  float sky, skygsh; int disc, grid; float gdepth, gcell, gwidth, grmax, gtwist, gphase, gflow, gopac, gz0, gcol[3], gcol2[3];
  float eta, resc; int maxit; bool inside; float sr, sg, sb, hr, hg, hb; GemiHal gemi; bool nehir; float nr, nt, ns, nop, nc[3], nc2[3];
};
struct Out { vf r, g, b, T, dx, dy, dz, gs; vm esc; };

SI vf cubic(vf a, vf b, vf da, vf db, vf s) {
  vf s2 = s * s, s3 = s2 * s;
  return a * (vf(2.f) * s3 - vf(3.f) * s2 + vf(1.f)) + b * (vf(3.f) * s2 - vf(2.f) * s3) + da * (s3 - vf(2.f) * s2 + s) + db * (s3 - s2);
}
SI vf bl_r(vf X, vf Y, vf Z, vf a) { vf bb = X * X + Y * Y + Z * Z - a * a; return vsqrt(vf(0.5f) * (bb + vsqrt(bb * bb + vf(4.f) * a * a * Z * Z))); }
SI vf funnel(const Ctx& c, vf r) { vf q = vmax(vf(1.f) - vf(c.rh) * rcp(vmax(r, c.rh * 1.0001f)), 1e-4f); return vf(c.gz0) + vf(c.gdepth * 0.5f) * vlog(q); }

static void trace(const Ctx& c, const Tetrad& te, vf nR, vf nU, vf nF, vf jit, vf zar, float pixang, bool shade, int skylev, Out& o) {
  St s; s.x = te.pos[0]; s.y = te.pos[1]; s.z = te.pos[2];
  const float (*q)[4] = te.q; auto low = [&](int m) { return vf(-q[0][m]) + nR * vf(q[1][m]) + nU * vf(q[2][m]) + nF * vf(q[3][m]); };
  vf pt = low(0); s.px = low(1); s.py = low(2); s.pz = low(3);
  vf Lq = s.x * s.py - s.y * s.px, a = c.a, t = 0.f, dist = 0.f, R = 0.f, G = 0.f, B = 0.f, Tr = 1.f, Tg = 1.f, Tb = 1.f;
  vm act = 0xffff, esc = 0; Dv k1; vf r = rhs(s, pt, a, k1);
  float resc = std::max(c.resc, (float)te.r * 1.5f);
  vf capr = c.inside ? vf(0.03f) : vf(c.rh + std::min(0.004f * c.rh, 0.5f * ((float)te.r - c.rh)));
  vf pmax = vmax((s.px * s.px + s.py * s.py + s.pz * s.pz) * vf(900.f), vf(2500.f) * pt * pt);
  const float rmin = DA.rin * 0.63f, rmaks = DA.rout * 1.11f, WM = GENEL.wm * 0.98f, fl = DA.flare, hrk = DA.hr;
  for (int it = 0; it < c.maxit && act; it++) {
    vf v2 = k1.x * k1.x + k1.y * k1.y + k1.z * k1.z, iv = rsqrt(vmax(v2, 1e-12f)), L = vf(c.eta) * vmax(r - vf(0.55f * c.rh), vf(0.12f * c.rh));
    vf p2 = s.px * s.px + s.py * s.py + s.pz * s.pz, f2 = k1.px * k1.px + k1.py * k1.py + k1.pz * k1.pz;
    vf lim = vf(0.22f) * p2 * rsqrt(vmax(p2, 1e-12f)) * rsqrt(vmax(f2, 1e-12f)), h = vmin(L * iv, lim); h = _mm512_maskz_mov_ps(act, h.v);
    Dv k2, k3, k4; vf hh = h * vf(0.5f), h6 = h * vf(1.f / 6.f);
    rhs(adv(s, k1, hh), pt, a, k2); rhs(adv(s, k2, hh), pt, a, k3); rhs(adv(s, k3, h), pt, a, k4);
    St n;
#define C4(f) (k1.f + vf(2.f) * (k2.f + k3.f) + k4.f)
    n.x = s.x + h6 * C4(x); n.y = s.y + h6 * C4(y); n.z = s.z + h6 * C4(z); n.px = s.px + h6 * C4(px); n.py = s.py + h6 * C4(py); n.pz = s.pz + h6 * C4(pz);
    vf dt = h6 * C4(t); Dv kn; vf rn = rhs(n, pt, a, kn), len = h * v2 * iv;

    vf gs = 1.f, gr = 0.f, gg = 0.f, gb = 0.f; vm gm = 0;
    if (shade && c.gemi.var) {
      const float Rg = GYARI * c.gemi.s; vf ex = n.x - s.x, ey = n.y - s.y, ez = n.z - s.z, ox = s.x - vf(c.gemi.p[0]), oy = s.y - vf(c.gemi.p[1]), oz = s.z - vf(c.gemi.p[2]), ee = vmax(ex * ex + ey * ey + ez * ez, 1e-12f), tt = clamp(-(ox * ex + oy * ey + oz * ez) * rcp(ee), 0.f, 1.f), qx = ox + ex * tt, qy = oy + ey * tt, qz = oz + ez * tt;
      vm ya = act & (Tg > vf(0.004f)) & ((qx * qx + qy * qy + qz * qz) < vf(Rg * Rg));
      if (ya) {
        alignas(64) float A[6][16], O[4][16], J[2][16]; _mm512_store_ps(A[0], s.x.v); _mm512_store_ps(A[1], s.y.v); _mm512_store_ps(A[2], s.z.v); _mm512_store_ps(A[3], n.x.v); _mm512_store_ps(A[4], n.y.v); _mm512_store_ps(A[5], n.z.v); _mm512_store_ps(J[0], jit.v); _mm512_store_ps(J[1], zar.v);
        for (int k = 0; k < 16; k++) { O[0][k] = 1.f; O[1][k] = O[2][k] = O[3][k] = 0.f; if (!((ya >> k) & 1)) continue; float a0[3] = {A[0][k], A[1][k], A[2][k]}, b0[3] = {A[3][k], A[4][k], A[5][k]}, L3[3]; uint32_t th, t2; memcpy(&th, &J[0][k], 4); memcpy(&t2, &J[1][k], 4); th = th * 0x9e3779b1u ^ t2 * 0x85ebca77u; float t0 = gemi_vur(c.gemi, a0, b0, th + k * 7919u + it * 104729u, L3); if (t0 <= 1.f) { O[0][k] = t0; O[1][k] = L3[0]; O[2][k] = L3[1]; O[3][k] = L3[2]; gm |= (vm)(1u << k); } }
        gs = _mm512_load_ps(O[0]); gr = _mm512_load_ps(O[1]); gg = _mm512_load_ps(O[2]); gb = _mm512_load_ps(O[3]);
      }
    }
    if (shade && c.disc) {
      vf rmx = vmax(r, rn), rmn = vmin(r, rn), Hs = vf(hrk * WM) * rmx * vpow(rmx * vf(1.f / DA.rin), fl);
      vf dz = n.z - s.z; dz = sel(vabs(dz) < vf(1e-7f), vf(1e-7f), dz); vf iz = rcp(dz), sa = (-Hs - s.z) * iz, sb = (Hs - s.z) * iz;
      vf s0 = clamp(vmin(sa, sb), 0.f, 1.f), s1 = vmin(clamp(vmax(sa, sb), 0.f, 1.f), gs);
      vm hit = act & (rmx > vf(rmin)) & (rmn < vf(rmaks)) & (s1 > s0) & (Tg > vf(0.004f));
      if (hit) {
        vf seg = (s1 - s0) * len, foot = vmax(dist * vf(pixang), 1e-4f), slope = vabs(dz) * rcp(vmax(len, 1e-9f));
        vf want = vmax(vf(c.samp * hrk) * rmn * vpow(rmn * vf(1.f / DA.rin), fl) * rcp(slope + vf(0.30f)), foot * vf(0.8f));
        int N = std::min(128, std::max(1, (int)ceilf(hmax(hit, seg * rcp(want))))); vf ds = (s1 - s0) * vf(1.f / N), dl = ds * len, jj = fract(jit + vf(0.61803399f * (it % 64)));
        struct Paket { vf rr, w, H, g, gaz, toz, isi, isik, sg, sd, tot; vm m; };
        auto oku = [&](vm m, vf sp, vf dl, Paket& P) {
          P.m = 0; P.tot = 0.f; vf X = cubic(s.x, n.x, k1.x * h, kn.x * h, sp), Y = cubic(s.y, n.y, k1.y * h, kn.y * h, sp), Z = cubic(s.z, n.z, k1.z * h, kn.z * h, sp), rr = bl_r(X, Y, Z, a);
          m &= (rr > vf(rmin)) & (rr < vf(rmaks)) & (Tg > vf(0.004f)); if (!m) return;
          vf lr = vlog(rr), H = vf(hrk) * rr * vpow(rr * vf(1.f / DA.rin), fl), r15 = rr * vsqrt(rr), Om = rcp(r15 + a), te2 = vf(c.time) - vf(c.gecik) * (vabs(t + dt * sp) - vf((float)te.r));
          vf u = (vatan2(Y, X) - Om * te2) * vf(INV2PI); u = u - vfloor(u);
          vf q4[4]; vm ok, ince = 0; vf w = Z * rcp(H);
          if (YAKIN.var) { vf y4[4]; for (int e = 0; e < 4; e++) q4[e] = y4[e] = 0.f; ince = ornek(YAKIN, u, lr, w, foot, rr, zar, m, y4); ok = m & (vm)~ince; if (ok) ok = ornek(GENEL, u, lr, w, foot, rr, zar, ok, q4); for (int e = 0; e < 4; e++) q4[e] = sel(ince, y4[e], q4[e]); ok |= ince; }
          else ok = ornek(GENEL, u, lr, w, foot, rr, zar, m, q4);
          if (!ok) return; vf gaz = q4[0], toz = q4[1], isi = q4[2], isik = q4[3]; m = ok & ((gaz + toz) > vf(1e-3f)); if (c.serit > 0) m |= ok & (rr < vf(DA.rin * 1.85f)) & (rr > vf(DA.rin * 0.80f)); if (!m) return;
          if (c.ince > 0) {
            const float tx0 = YAKIN.var ? (YAKIN.v1 - YAKIN.v0) / YAKIN.nv[0] * 15.f : (GENEL.v1 - GENEL.v0) / GENEL.nv[0] * 15.f; vm yk = m & (foot < vf(tx0 * 1.2f)) & ((gaz + toz) > vf(2e-3f));
            if (yk) { vf nn, gl, di = smooth(DA.rin * 1.15f, DA.rin * 1.9f, rr); ince_doku(u, lr, w, rr, foot, tx0, yk, nn, gl); nn = nn * di; gl = gl * di; vf e = vexp(nn * vf(1.5f * c.ince)); gaz = sel(yk, gaz * e, gaz); toz = sel(yk, toz * vexp(nn * vf(-0.7f * c.ince)), toz); isi = sel(yk, isi + nn * vf(0.35f * c.ince), isi); isik = sel(yk, isik * vexp(clamp(gl * vf(2.6f * c.ince), -1.6f, 1.2f)), isik); }
          }
          if (c.serit > 0) {
            vf as = vf(c.serit) * (vf(1.f) - smooth(DA.rin * 1.25f, DA.rin * 2.9f, rr)); vm yk = m & (as > vf(0.01f));
            if (yk) { vf nn = serit_doku(u, lr, w, rr, foot, yk) * as; isi = sel(yk, clamp(isi * (vf(1.f) - vf(0.5f) * sat(as)) + nn * vf(2.3f) - vf(0.25f) * as, -2.8f, 1.3f), isi); gaz = sel(yk, gaz * vexp(nn * vf(1.2f)), gaz);
              // en içte pamuk gibi kümeler yerine düzgün, ince bir tabaka
              vf dz2 = vf(1.f) - vf(0.88f) * smooth(DA.rin * 0.99f, DA.rin * 1.20f, rr), duz = vf(2.6f) * vexp(w * w * vf(-1.5f) + nn * vf(0.9f) - vmax(vf(DA.rin * 1.02f) - rr - nn * vf(0.10f), 0.f) * vf(5.5f)) * smooth(DA.rin * 0.80f, DA.rin * 0.90f, rr); gaz = sel(yk, mix(gaz, duz, dz2), gaz); toz = sel(yk, toz * (vf(1.f) - dz2), toz); }
          }
          vf den = rr * rr * rr - vf(3.f) * rr * rr + vf(2.f) * a * r15, ut = (r15 + a) * rsqrt(vmax(den, 0.25f)), k = vf(c.dens) * dl * rcp(H), sg = k * gaz, sd = k * toz * vf(c.tozk);
          P.g = rcp(vmax(ut * (pt + Om * Lq), 0.05f)); P.sg = _mm512_maskz_mov_ps(m, sg.v); P.sd = _mm512_maskz_mov_ps(m, sd.v); P.tot = P.sg + P.sd; P.rr = rr; P.w = w; P.H = H; P.gaz = gaz; P.toz = toz; P.isi = isi; P.isik = isik; P.m = m;
        };
        auto topla = [&](const Paket& P, vm m) {
          m &= P.m; if (!m) return; vf x0 = P.rr * vf(1.f / DA.rin), sg = _mm512_maskz_mov_ps(m, P.sg.v), sd = _mm512_maskz_mov_ps(m, P.sd.v), tot = sg + sd;
          // ısıl ışıma: içte beyaz kor, dışta yalnızca orta düzlemin derinliği turuncu yanar
          vf cr, cg, cb; bbody(vf(c.tin) * vpow(x0, -c.pT) * vexp(P.isi * vf(0.24f)) * vpow(P.g, c.gsh), cr, cg, cb);
          vf It = vf(c.emis) * vpow(x0, -c.pB) * vpow(P.g, c.beam) * vexp(P.isi * vf(0.85f) - P.w * P.w * vf(c.orta) * smooth(1.2f, 2.6f, x0)), Is = vf(c.sac) * rcp(x0 * x0) * P.isik * vpow(P.g, 0.6f * c.beam);
          vf al = (vf(1.f) - vexp(-tot)) * rcp(vmax(tot, 1e-9f)), ss = (sd + sg * vf(c.gazsac)) * al, st = sg * al;
          R += Tr * (st * It * cr + ss * Is * vf(c.sr)); G += Tg * (st * It * cg + ss * Is * vf(c.sg)); B += Tb * (st * It * cb + ss * Is * vf(c.sb));
          Tr *= vexp(-(sg + sd * vf(0.74f))); Tg *= vexp(-(sg + sd)); Tb *= vexp(-(sg + sd * vf(1.34f)));
        };
        const int KS = 5; vf jk = fract(jj * vf(3.7f) + vf(0.21f));
        for (int j = 0; j < N; j++) {
          if ((j & 3) == 3 && !(hit & (Tg > vf(0.004f)))) break;
          Paket P; oku(hit, s0 + (vf(j) + jj) * ds, dl, P); if (!P.m) continue;
          vm yog = P.m & (P.tot > vf(0.30f)); topla(P, P.m & (vm)~yog);
          // yoğun yüzeye giriş: aralık beşe bölünür, yüzeyin yeri titremez
          if (yog) for (int k = 0; k < KS; k++) { vm ac = yog & (Tg > vf(0.004f)); if (!ac) break; Paket Q; oku(ac, s0 + (vf(j) + (vf(k) + jk) * vf(1.f / KS)) * ds, dl * vf(1.f / KS), Q); topla(Q, ac); }
        }
      }
    }
    if (shade && c.haze > 0) {         // diskin üstünde asılı duran sıcak, seyrek gaz
      vf mz = vabs(s.z + n.z) * vf(0.5f), mr = (r + rn) * vf(0.5f), e = vf(c.haze) * vexp(-mz * rcp(vf(c.hazeh) * mr)) * smooth(1.8f, 5.5f, mr) * vpow(mr * vf(1.f / 6.f), -3.4f) * len; e = _mm512_maskz_mov_ps(act & (mr < vf(80.f)), e.v);
      R += Tr * e * vf(c.hr); G += Tg * e * vf(c.hg); B += Tb * e * vf(c.hb);
    }
    if (shade && c.grid) {
      vf F0 = funnel(c, r), F1 = funnel(c, rn), d0 = s.z - F0, d1 = n.z - F1;
      vm cr = act & _mm512_cmp_ps_mask((d0 * d1).v, _mm512_setzero_ps(), _CMP_LT_OQ) & (vmin(r, rn) < vf(c.grmax));
      if (cr) {
        vf lo = 0.f, hi = 1.f, X, Y, Z, rr;
        for (int j = 0; j < 9; j++) {
          vf md = (lo + hi) * vf(0.5f); X = cubic(s.x, n.x, k1.x * h, kn.x * h, md); Y = cubic(s.y, n.y, k1.y * h, kn.y * h, md); Z = cubic(s.z, n.z, k1.z * h, kn.z * h, md); rr = bl_r(X, Y, Z, a);
          vm same = ((Z - funnel(c, rr)) * d0) > vf(0.f); lo = sel(same, md, lo); hi = sel(same, hi, md);
        }
        vf foot = vmax((dist + lo * len) * vf(pixang), 1e-5f), dF = vf(c.gdepth * 0.5f * c.rh) * rcp(vmax(rr * (rr - vf(c.rh)), 0.02f)), inr = rsqrt(vf(1.f) + dF * dF), irr = rcp(vmax(rr, 1e-3f));
        vf cosv = vabs((k1.x * (-dF * X * irr * inr) + k1.y * (-dF * Y * irr * inr) + k1.z * inr) * iv), ft = foot * rcp(vmax(cosv, 0.06f));
        vf tw = vf(c.gtwist) * rcp(rr * rr * vmax(rr - vf(0.6f * c.rh), 0.2f)), ph = vatan2(Y, X) - tw * vf(8.f), ring = vlog(rr) * vf(1.f / c.gcell) + vf(c.gphase); int nrad = (int)lroundf(TAU / c.gcell); vf spoke = ph * vf(INV2PI * nrad);
        auto line = [&](vf coord, vf scale, float wpx) { vf dl = vabs(fract(coord + vf(0.5f)) - vf(0.5f)) * scale, w0 = vf(c.gwidth) * rr * vf(0.01f) * vf(wpx), wd = vmax(w0, ft * vf(0.75f)), cov = vmin(w0 * rcp(wd), 1.f), q2 = dl * rcp(wd); return vexp(-q2 * q2 * vf(0.9f)) * cov + vexp(-dl * rcp(w0 * vf(7.f) + ft)) * vf(0.10f) * cov; };
        vf arc = rr * vf(c.gcell) * vsqrt(vf(1.f) + dF * dF), per = rr * vf(TAU / nrad), L1 = line(ring, arc, 1.f) + line(spoke, per, 1.f), L2 = (line(ring * vf(4.f), arc * vf(0.25f), 0.35f) + line(spoke * vf(4.f), per * vf(0.25f), 0.35f)) * vf(0.22f);
        vf fade = (vf(1.f) - smooth(c.grmax * 0.45f, c.grmax, rr)), pulse = vf(1.f) + vf(1.6f) * vexp(-vabs(fract(vlog(rr) * vf(0.55f) + vf(c.gflow)) - vf(0.5f)) * vf(11.f)), dep = sat(vf(-0.16f) * (Z - vf(c.gz0)));
        vf I = vf(c.grid) * (L1 + L2) * fade * pulse; I = _mm512_maskz_mov_ps(cr, I.v); vf al = _mm512_maskz_mov_ps(cr, (vf(c.gopac) * fade).v);
        R += Tr * I * mix(c.gcol[0], c.gcol2[0], dep); G += Tg * I * mix(c.gcol[1], c.gcol2[1], dep); B += Tb * I * mix(c.gcol[2], c.gcol2[2], dep); Tr *= vf(1.f) - al; Tg *= vf(1.f) - al; Tb *= vf(1.f) - al;
      }
    }
    if (shade && c.nehir) {
      vm cr = act & (vm)~(gm & (gs < vf(0.5f))) & _mm512_cmp_ps_mask((s.z * n.z).v, _mm512_setzero_ps(), _CMP_LE_OQ) & (vmin(r, rn) < vf(c.nr)) & (vmax(r, rn) > vf(c.rh));
      if (cr) {
        vf u = clamp(s.z * rcp(sel(vabs(s.z - n.z) < vf(1e-6f), vf(1e-6f), s.z - n.z)), 0.f, 1.f); for (int j = 0; j < 2; j++) { vf z0 = cubic(s.z, n.z, k1.z * h, kn.z * h, u), z1 = cubic(s.z, n.z, k1.z * h, kn.z * h, u + vf(0.01f)); u = clamp(u - z0 * rcp(sel(vabs(z1 - z0) < vf(1e-7f), vf(1e-7f), z1 - z0)) * vf(0.01f), 0.f, 1.f); }
        vf X = cubic(s.x, n.x, k1.x * h, kn.x * h, u), Y = cubic(s.y, n.y, k1.y * h, kn.y * h, u), rr = bl_r(X, Y, vf(0.f), a); vm ic = cr & (rr > vf(c.rh)) & (rr < vf(c.nr));
        if (ic) {
          // serbest düşen uzay: dr/dt = -sqrt(2/r); rho onunla birlikte akan koordinattır. Akım çizgileri dönmeyle sarılır.
          vf foot = vmax((dist + u * len) * vf(pixang), 1e-5f), cz = vmax(vabs(kn.z) * iv, 0.05f), srr = vsqrt(rr), rho = vf(0.47140452f) * rr * srr + vf(c.nt), ph = (vatan2(Y, X) + vf(c.ns) * vlog(rr)) * vf(INV2PI), v = vf(1.41421356f) * rcp(srr);
          auto cizgi = [&](vf k, vf adim, float gen) { vf d = vabs(k - vfloor(k + vf(0.5f))) * adim, w0 = vf(gen), w1 = vmax(w0, foot * rcp(cz) * vf(0.8f)), q = d * rcp(w1); return vexp(-q * q) * w0 * rcp(w1); };
          vf I = 0.f, par = 0.f; float NN = 72.f;
          for (int k = 0; k < 4; k++) {      // dört kat akım çizgisi; her çizginin parlaklığı boyunca damlalar akar
            vf kk = ph * vf(NN) + vf(0.37f * k), id = vfloor(kk + vf(0.5f)), adim = rr * vf(TAU / NN); vf idm = id - vfloor(id * vf(1.f / NN)) * vf(NN), h1 = fract((idm + vf(17.f * k + 3.f)) * vf(0.1031f)), h2 = h1 * (h1 + vf(33.33f)), rs = fract(h2 * (h2 + h2)), dal = fract(rho * vf(0.055f + 0.016f * k) + rs * vf(17.f)), dam = vexp(-dal * vf(5.5f)) + vexp((dal - vf(1.f)) * vf(60.f)), gor = sat(adim * rcp(foot * rcp(cz)) * vf(0.35f) - vf(0.4f));
            vf c0 = cizgi(kk, adim, 0.006f + 0.010f / (k + 1)); I += c0 * gor * (vf(0.10f) + dam * (vf(0.25f) + vf(1.35f) * rs * rs)); par += c0 * gor * dam * rs * rs * rs; NN *= 2.f;
          }
          vf hal = cizgi(rho * vf(1.f / 7.f), v * vf(7.f), 0.016f); I += hal * vf(0.55f);          // eş zamanda bırakılmış halkalar: yaklaştıkça açılır
          vf dal2 = pnoise(ph * vf(48.f) - vfloor(ph * vf(48.f / 48.f)) * vf(48.f), rho * vf(0.35f), vf(0.5f), 48, _mm512_set1_epi32(911)); I = I * (vf(1.f) + dal2 * vf(0.6f)) + sat(dal2) * vf(0.05f);
          vf kr = vsqrt(vmax(vf(1.f) - vf(c.rh) * rcp(rr), 0.f)), sol = smooth(0.f, 0.22f, kr) * (vf(1.f) - smooth(c.nr * 0.35f, c.nr, rr)), pw = vpow(rr * vf(1.f / 6.f), -0.85f), ss = sat(vf(5.5f) * rcp(rr) - vf(0.15f)); I = I * sol * pw; I = _mm512_maskz_mov_ps(ic, I.v); vf al = _mm512_maskz_mov_ps(ic, (vf(c.nop) * sol).v);
          R += Tr * I * (mix(c.nc[0], c.nc2[0], ss) + par * vf(0.8f)); G += Tg * I * (mix(c.nc[1], c.nc2[1], ss) + par * vf(0.8f)); B += Tb * I * (mix(c.nc[2], c.nc2[2], ss) + par * vf(0.8f)); Tr *= vf(1.f) - al; Tg *= vf(1.f) - al; Tb *= vf(1.f) - al;
        }
      }
    }
    if (gm) { R += Tr * _mm512_maskz_mov_ps(gm, gr.v); G += Tg * _mm512_maskz_mov_ps(gm, gg.v); B += Tb * _mm512_maskz_mov_ps(gm, gb.v); Tr = _mm512_mask_mov_ps(Tr.v, gm, _mm512_setzero_ps()); Tg = _mm512_mask_mov_ps(Tg.v, gm, _mm512_setzero_ps()); Tb = _mm512_mask_mov_ps(Tb.v, gm, _mm512_setzero_ps()); }
    s = n; k1 = kn; r = rn; t += dt; dist += len;
    vf rad = s.x * k1.x + s.y * k1.y + s.z * k1.z, pp = s.px * s.px + s.py * s.py + s.pz * s.pz;
    vm cap = (r < capr) | (pp > pmax) | (Tg < vf(0.004f)), out = (r > vf(resc)) & (rad > vf(0.f)) & (vm)~cap; esc |= act & out; act &= ~(cap | out);
  }
  vf iv = rsqrt(vmax(k1.x * k1.x + k1.y * k1.y + k1.z * k1.z, 1e-12f)); o.dx = k1.x * iv; o.dy = k1.y * iv; o.dz = k1.z * iv; o.esc = esc; o.gs = rcp(vmax(pt, 1e-3f));
  if (shade && esc && c.sky > 0) {
    vf r0, g0, b0; sky_sample(skylev, o.dx, o.dy, o.dz, r0, g0, b0); vf I = vf(c.sky) * vpow(o.gs, c.skygsh);
    R += Tr * vf(_mm512_maskz_mov_ps(esc, (r0 * I).v)); G += Tg * vf(_mm512_maskz_mov_ps(esc, (g0 * I).v)); B += Tb * vf(_mm512_maskz_mov_ps(esc, (b0 * I).v));
  }
  o.r = R; o.g = G; o.b = B; o.T = _mm512_maskz_mov_ps(esc, Tg.v);
}

// ---- yıldızlar: her pikselin gökyüzünde kapladığı bükülmüş dörtgene düşen yıldızı bul -------
static void splat_stars(const Ctx& c, const double* p, const Tetrad& te, int W, int H, int x0, int y0, int x1, int y1,
                        const float* rgba, float* out, float gain) {
  int w = x1 - x0, h = y1 - y0, w1 = w + 1, h1 = h + 1;
  int ws = (w1 + 15) & ~15;
  std::vector<float> D((size_t)ws * h1 * 3); std::vector<uint8_t> ok((size_t)ws * h1); std::vector<float> gg((size_t)ws * h1);
  double tx = p[p_tanx], ty = tx * H / W;
  // yalnız yıldızın görünebileceği yerlerin ışını izlenir: gazın, gölgenin ve geminin arkası atlanır
  auto acik = [&](int j, int i) { for (int y = std::max(0, j - 1); y <= std::min(h - 1, j); y++) for (int x = std::max(0, i - 1); x <= std::min(w - 1, i + 15); x++) if (rgba[((size_t)y * w + x) * 4 + 3] >= 0.01f) return true; return false; };
#pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < h1; j++)
    for (int i = 0; i < ws; i += 16) {
      if (!acik(j, i)) continue;
      alignas(64) float fx[16]; for (int k = 0; k < 16; k++) fx[k] = 2.f * (x0 + i + k) / W - 1.f;
      vf X = (vf(_mm512_load_ps(fx)) + vf(p[p_shx])) * vf(tx), Y = vf((1.f - 2.f * (y0 + j) / H + p[p_shy]) * ty);
      Out o; if (p[p_proj] == 2) { vf q = X * X + Y * Y, n = rcp(vf(1.f) + q); trace(c, te, X * vf(2.f) * n, Y * vf(2.f) * n, (vf(1.f) - q) * n, vf(0.5f), vf(0.5f), 0.f, false, 0, o); }
      else { vf n = rsqrt(X * X + Y * Y + vf(1.f)); trace(c, te, X * n, Y * n, n, vf(0.5f), vf(0.5f), 0.f, false, 0, o); }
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

extern "C" int dv_nparam() { return p_count; }
extern "C" double dv_isco(double a) {
  double z1 = 1 + cbrt(1 - a*a) * (cbrt(1 + a) + cbrt(1 - a)), z2 = sqrt(3*a*a + z1*z1);
  return 3 + z2 - sqrt((3 - z1) * (3 + z1 + 2*z2));
}

// out: (y1-y0) x (x1-x0) x 4 float; doğrusal RGB + gökyüzüne ulaşan geçirgenlik
extern "C" int dv_render(const double* p, float* out) {
  if (!READY) dv_init(420000);
  _MM_SET_FLUSH_ZERO_MODE(_MM_FLUSH_ZERO_ON);
  Ctx c; memset(&c, 0, sizeof c);
#define F(n) c.n = (float)p[p_##n]
  c.a = p[p_spin]; c.rh = 1 + sqrt(1 - p[p_spin] * p[p_spin]);
  F(dens); F(emis); F(tin); F(pT); F(pB); F(beam); F(gsh); F(sac); F(sacT); F(tozk); F(orta); F(gazsac); F(haze); F(hazeT); F(hazeh); F(samp); F(gecik); F(ince); F(serit); F(sky); F(skygsh);
  F(gdepth); F(gcell); F(gwidth); F(grmax); F(gtwist); F(gphase); F(gflow); F(gopac); F(gz0); F(eta); F(resc);
  c.disc = p[p_disc] > 0 && GENEL.var; c.grid = p[p_grid] > 0; c.maxit = (int)p[p_maxit];
  { vf r, g, b; bbody(vf(c.sacT), r, g, b); c.sr = _mm512_cvtss_f32(r.v); c.sg = _mm512_cvtss_f32(g.v); c.sb = _mm512_cvtss_f32(b.v); bbody(vf(c.hazeT), r, g, b); c.hr = _mm512_cvtss_f32(r.v); c.hg = _mm512_cvtss_f32(g.v); c.hb = _mm512_cvtss_f32(b.v); }
  for (int k = 0; k < 3; k++) { c.gcol[k] = p[p_gcol + k] * p[p_grid]; c.gcol2[k] = p[p_gcol2 + k] * p[p_grid]; }
  c.gemi.var = p[p_gemi] > 0 && GP[0].s && p[p_proj] != 1;
  { GemiHal& g = c.gemi; for (int k = 0; k < 3; k++) { g.p[k] = p[p_gemip + k]; g.isik[k] = p[p_gemiisik + k]; } for (int k = 0; k < 9; k++) g.R[k] = p[p_gemiR + k]; g.ca = cos(p[p_gemia]); g.sa = sin(p[p_gemia]); g.s = p[p_gemis]; g.ort = p[p_gemiort]; g.par = p[p_gemipar]; }
  c.nehir = p[p_nehir] > 0; c.nr = p[p_nehirr]; c.nt = p[p_nehirt]; c.ns = p[p_nehirs]; c.nop = p[p_nehirop]; for (int k = 0; k < 3; k++) { c.nc[k] = p[p_nehircol + k] * p[p_nehir]; c.nc2[k] = p[p_nehircol2 + k] * p[p_nehir]; }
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
  float tx = p[p_tanx], ty = tx * H / W, pixang = proj == 1 ? (float)M_PI / H : proj == 2 ? 4 * tx / W : 2 * tx / W;
  int lev = 0; { double px = proj == 1 ? 2 * M_PI / W : 2 * tx / W; double tex = 2 * M_PI / SKY[0].w; while (lev + 1 < (int)SKY.size() && tex * (1 << (lev + 1)) < px * 1.5) lev++; }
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
          alignas(64) float fx[16], fy[16], jt[16], zr[16];
          for (int k = 0; k < 16; k++) {
            int X = x0 + bx + (k & 3), Y = y0 + by + (k >> 2);
            uint32_t hh = (uint32_t)X * 73856093u ^ (uint32_t)Y * 19349663u ^ (uint32_t)seed * 83492791u; hh ^= hh >> 15; hh *= 0x2c1b3c6du; hh ^= hh >> 12; hh *= 0x297a2d39u; hh ^= hh >> 15;
            float r1 = (hh & 0xffff) / 65536.f, r2 = (hh >> 16) / 65536.f;
            float j1 = r1 + s * 0.7548776662f, j2 = r2 + s * 0.5698402910f; j1 -= floorf(j1); j2 -= floorf(j2);
            auto tent = [](float u) { return u < 0.5f ? sqrtf(2 * u) - 1 : 1 - sqrtf(2 - 2 * u); };
            fx[k] = X + (ST > 1 ? 0.5f + 0.85f * tent(j1) : 0.5f); fy[k] = Y + (ST > 1 ? 0.5f + 0.85f * tent(j2) : 0.5f);
            { float ig = 52.9829189f * fmodf(0.06711056f * X + 0.00583715f * Y, 1.f); ig -= floorf(ig); float a = ig + 0.61803399f * (s + 5.f * (seed % 1021)); jt[k] = a - floorf(a); float b = r1 + 0.7548776662f * (s + 3 * (seed % 1021)); zr[k] = b - floorf(b); }
          }
          vf X = _mm512_load_ps(fx), Y = _mm512_load_ps(fy), nR, nU, nF;
          if (proj != 1) {
            vf A = (X * vf(2.f / W) - vf(1.f) + vf(p[p_shx])) * vf(tx), B = (vf(1.f) - Y * vf(2.f / H) + vf(p[p_shy])) * vf(ty);
            if (proj == 2) { vf q = A * A + B * B, n = rcp(vf(1.f) + q); nR = A * vf(2.f) * n; nU = B * vf(2.f) * n; nF = (vf(1.f) - q) * n; }      // stereografik: 180 dereceden geniş bakış, tanx = tan(yarı açı / 2)
            else { vf n = rsqrt(A * A + B * B + vf(1.f)); nR = A * n; nU = B * n; nF = n; }
          } else {   // Blender'ın eşdikdörtgen düzeni; eksenler x, y, z
            alignas(64) float a1[16], a2[16], a3[16];
            for (int k = 0; k < 16; k++) { float ph = -(fx[k] / W - 0.5f) * 2 * (float)M_PI, th = (0.5f - fy[k] / H) * (float)M_PI; a1[k] = cosf(th) * cosf(ph); a2[k] = cosf(th) * sinf(ph); a3[k] = sinf(th); }
            nR = _mm512_load_ps(a1); nU = _mm512_load_ps(a2); nF = _mm512_load_ps(a3);
          }
          int ti = s % S; cc.time = tm[ti];
          Out o; trace(cc, te[ti], nR, nU, nF, _mm512_load_ps(jt), _mm512_load_ps(zr), pixang, true, lev, o);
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
  if (p[p_stars] > 0 && proj != 1) {
    std::vector<float> tr(out, out + (size_t)w * h * 4);
    splat_stars(c, p, mk(0.5), W, H, x0, y0, x1, y1, tr.data(), out, (float)p[p_stars]);
  }
  return 0;
}

// Doğrusal RGBA görüntüyü Mitchell–Catmull arası yumuşak bikübik süzgeçle büyütür (parlak noktalar taşmasın diye log uzayında)
extern "C" void dv_buyut(const float* in, int w0, int h0, float* out, int w, int h) {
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
