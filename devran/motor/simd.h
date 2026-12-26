// 16 ışını aynı anda işleyen AVX-512 sarmalayıcıları ve hızlı matematik.
#pragma once
#include <immintrin.h>
#include <cstdint>

typedef __mmask16 vm;

struct vi {
  __m512i v;
  vi() {}
  vi(__m512i a) : v(a) {}
  vi(int a) : v(_mm512_set1_epi32(a)) {}
};
struct vf {
  __m512 v;
  vf() {}
  vf(__m512 a) : v(a) {}
  vf(float a) : v(_mm512_set1_ps(a)) {}
  vf(double a) : v(_mm512_set1_ps((float)a)) {}
  vf(int a) : v(_mm512_set1_ps((float)a)) {}
};

#define SI static inline __attribute__((always_inline))

SI vf operator+(vf a, vf b) { return _mm512_add_ps(a.v, b.v); }
SI vf operator-(vf a, vf b) { return _mm512_sub_ps(a.v, b.v); }
SI vf operator*(vf a, vf b) { return _mm512_mul_ps(a.v, b.v); }
SI vf operator/(vf a, vf b) { return _mm512_div_ps(a.v, b.v); }
SI vf operator-(vf a) { return _mm512_xor_ps(a.v, _mm512_set1_ps(-0.f)); }
SI vf& operator+=(vf& a, vf b) { a = a + b; return a; }
SI vf& operator-=(vf& a, vf b) { a = a - b; return a; }
SI vf& operator*=(vf& a, vf b) { a = a * b; return a; }
SI vm operator<(vf a, vf b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_LT_OQ); }
SI vm operator>(vf a, vf b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_GT_OQ); }
SI vm operator<=(vf a, vf b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_LE_OQ); }
SI vm operator>=(vf a, vf b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_GE_OQ); }
SI vi operator+(vi a, vi b) { return _mm512_add_epi32(a.v, b.v); }
SI vi operator-(vi a, vi b) { return _mm512_sub_epi32(a.v, b.v); }
SI vi operator*(vi a, vi b) { return _mm512_mullo_epi32(a.v, b.v); }
SI vi operator^(vi a, vi b) { return _mm512_xor_si512(a.v, b.v); }
SI vi operator>>(vi a, int n) { return _mm512_srli_epi32(a.v, n); }
SI vf sel(vm m, vf t, vf f) { return _mm512_mask_blend_ps(m, f.v, t.v); }
SI vi sel(vm m, vi t, vi f) { return _mm512_mask_blend_epi32(m, f.v, t.v); }
SI vf vmin(vf a, vf b) { return _mm512_min_ps(a.v, b.v); }
SI vf vmax(vf a, vf b) { return _mm512_max_ps(a.v, b.v); }
SI vf vabs(vf a) { return _mm512_abs_ps(a.v); }
SI vf vfloor(vf a) { return _mm512_roundscale_ps(a.v, _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC); }
SI vf clamp(vf a, vf lo, vf hi) { return vmin(vmax(a, lo), hi); }
SI vf sat(vf a) { return clamp(a, 0.f, 1.f); }
SI vf mix(vf a, vf b, vf t) { return a + (b - a) * t; }
SI vf fmadd(vf a, vf b, vf c) { return _mm512_fmadd_ps(a.v, b.v, c.v); }
SI vf fract(vf a) { return a - vfloor(a); }
SI vf tofloat(vi a) { return _mm512_cvtepi32_ps(a.v); }
SI vi toint(vf a) { return _mm512_cvttps_epi32(a.v); }
SI vf rcp(vf a) {
  vf x = _mm512_rcp14_ps(a.v);
  return x * (vf(2.f) - a * x);
}
SI vf rsqrt(vf a) {
  vf x = _mm512_rsqrt14_ps(a.v);
  return x * (vf(1.5f) - vf(0.5f) * a * x * x);
}
SI vf vsqrt(vf a) { return _mm512_sqrt_ps(a.v); }
SI vf smooth(vf a, vf b, vf x) {
  vf t = sat((x - a) * rcp(b - a));
  return t * t * (vf(3.f) - vf(2.f) * t);
}

SI vf vexp(vf x) {
  x = clamp(x, -86.f, 86.f) * vf(1.44269504f);
  vf n = _mm512_roundscale_ps(x.v, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC);
  vf f = x - n;
  vf p = 1.8775767e-3f;
  p = fmadd(p, f, 8.9893397e-3f);
  p = fmadd(p, f, 5.5826318e-2f);
  p = fmadd(p, f, 2.4015361e-1f);
  p = fmadd(p, f, 6.9315308e-1f);
  p = fmadd(p, f, 9.9999994e-1f);
  return _mm512_scalef_ps(p.v, n.v);
}
SI vf vlog2(vf x) {
  vf e = _mm512_getexp_ps(x.v);
  vf m = _mm512_getmant_ps(x.v, _MM_MANT_NORM_1_2, _MM_MANT_SIGN_src);
  vf p = 0.0596515482674574969533f;
  p = fmadd(p, m, -0.465725644288844778798f);
  p = fmadd(p, m, 1.48116647521213171641f);
  p = fmadd(p, m, -2.52074962577807006663f);
  p = fmadd(p, m, 2.8882704548164776201f);
  return p * (m - vf(1.f)) + e;
}
SI vf vlog(vf x) { return vlog2(x) * vf(0.69314718f); }
SI vf vpow(vf a, float b) { return vexp(vlog(vmax(a, 1e-20f)) * vf(b)); }

SI vf vatan2(vf y, vf x) {
  vf ax = vabs(x), ay = vabs(y);
  vf mx = vmax(ax, ay), mn = vmin(ax, ay);
  vf a = mn * rcp(vmax(mx, 1e-20f));
  vf s = a * a;
  vf r = -0.0040540580f;
  r = fmadd(r, s, 0.0218612288f);
  r = fmadd(r, s, -0.0559098861f);
  r = fmadd(r, s, 0.0964200441f);
  r = fmadd(r, s, -0.1390853351f);
  r = fmadd(r, s, 0.1994653599f);
  r = fmadd(r, s, -0.3332985605f);
  r = fmadd(r, s, 0.9999993329f);
  r = r * a;
  r = sel(ay > ax, vf(1.57079633f) - r, r);
  r = sel(x < vf(0.f), vf(3.14159265f) - r, r);
  return sel(y < vf(0.f), -r, r);
}

// ---- gürültü -------------------------------------------------------------
alignas(64) static const float GX[16] = {1, -1, 1, -1, 1, -1, 1, -1, 0, 0, 0, 0, 1, -1, 0, 0};
alignas(64) static const float GY[16] = {1, 1, -1, -1, 0, 0, 0, 0, 1, -1, 1, -1, 1, 1, -1, -1};
alignas(64) static const float GZ[16] = {0, 0, 0, 0, 1, 1, -1, -1, 1, 1, -1, -1, 0, 0, 1, -1};

SI vf gdot(vi h, vf x, vf y, vf z) {
  __m512i i = _mm512_srli_epi32(h.v, 28);
  vf gx = _mm512_permutexvar_ps(i, _mm512_load_ps(GX));
  vf gy = _mm512_permutexvar_ps(i, _mm512_load_ps(GY));
  vf gz = _mm512_permutexvar_ps(i, _mm512_load_ps(GZ));
  return gx * x + gy * y + gz * z;
}
SI vi mixh(vi h) {
  h = h ^ (h >> 15);
  return h * vi(0x2c1b3c6d);
}
// Perlin gürültüsü; x ekseninde per hücrede bir tekrarlar (per<=0: tekrarsız).
SI vf pnoise(vf x, vf y, vf z, int per, vi seed) {
  vf fx = vfloor(x), fy = vfloor(y), fz = vfloor(z);
  vi ix = toint(fx), iy = toint(fy), iz = toint(fz);
  vi ix1 = ix + vi(1);
  if (per > 0) {
    vi P(per);
    ix = _mm512_mask_sub_epi32(ix.v, _mm512_cmpge_epi32_mask(ix.v, P.v), ix.v, P.v);
    ix1 = _mm512_mask_sub_epi32(ix1.v, _mm512_cmpge_epi32_mask(ix1.v, P.v), ix1.v, P.v);
  }
  x = x - fx; y = y - fy; z = z - fz;
  const vi K1(0x1b873593 | 1), K2(0x4cf5ad43 | 1), K3(0x2745937f | 1);
  vi hx0 = ix * K1, hx1 = ix1 * K1;
  vi hy0 = iy * K2, hy1 = hy0 + K2;
  vi hz0 = (iz * K3) ^ seed, hz1 = (iz * K3 + K3) ^ seed;
  vf x1 = x - vf(1.f), y1 = y - vf(1.f), z1 = z - vf(1.f);
  vf u = x * x * x * (x * (x * vf(6.f) - vf(15.f)) + vf(10.f));
  vf v = y * y * y * (y * (y * vf(6.f) - vf(15.f)) + vf(10.f));
  vf w = z * z * z * (z * (z * vf(6.f) - vf(15.f)) + vf(10.f));
  vi a00 = hx0 + hy0, a10 = hx1 + hy0, a01 = hx0 + hy1, a11 = hx1 + hy1;
  vf n000 = gdot(mixh(a00 ^ hz0), x, y, z);
  vf n100 = gdot(mixh(a10 ^ hz0), x1, y, z);
  vf n010 = gdot(mixh(a01 ^ hz0), x, y1, z);
  vf n110 = gdot(mixh(a11 ^ hz0), x1, y1, z);
  vf n001 = gdot(mixh(a00 ^ hz1), x, y, z1);
  vf n101 = gdot(mixh(a10 ^ hz1), x1, y, z1);
  vf n011 = gdot(mixh(a01 ^ hz1), x, y1, z1);
  vf n111 = gdot(mixh(a11 ^ hz1), x1, y1, z1);
  vf a = mix(mix(n000, n100, u), mix(n010, n110, u), v);
  vf b = mix(mix(n001, n101, u), mix(n011, n111, u), v);
  return mix(a, b, w);
}
SI vf rnd(vi h) {  // [0,1)
  h = h ^ (h >> 16); h = h * vi(0x7feb352d);
  h = h ^ (h >> 15); h = h * vi(0x846ca68b | 1);
  h = h ^ (h >> 16);
  return tofloat(h >> 8) * vf(1.f / 16777216.f);
}
SI float hsum(vf a) { return _mm512_reduce_add_ps(a.v); }
SI float hmax(vm m, vf a) { return _mm512_mask_reduce_max_ps(m, a.v); }

// Türevli Perlin gürültüsü; x ekseninde P hücrede bir tekrarlar. gx, gy: hücre koordinatına göre türev.
SI vf pgrad(vf x, vf y, vf z, vi P, vi seed, vf& ox, vf& oy) {
  vf fx = vfloor(x), fy = vfloor(y), fz = vfloor(z);
  vi ix = toint(fx), iy = toint(fy), iz = toint(fz), ix1 = ix + vi(1);
  ix = _mm512_mask_sub_epi32(ix.v, _mm512_cmpge_epi32_mask(ix.v, P.v), ix.v, P.v);
  ix1 = _mm512_mask_sub_epi32(ix1.v, _mm512_cmpge_epi32_mask(ix1.v, P.v), ix1.v, P.v);
  x = x - fx; y = y - fy; z = z - fz;
  const vi K1(0x1b873593 | 1), K2(0x4cf5ad43 | 1), K3(0x2745937f | 1);
  vi hx0 = ix * K1, hx1 = ix1 * K1, hy0 = iy * K2, hy1 = hy0 + K2, hz0 = (iz * K3) ^ seed, hz1 = (iz * K3 + K3) ^ seed;
  vf x1 = x - vf(1.f), y1 = y - vf(1.f), z1 = z - vf(1.f);
  auto fade = [](vf t) { return t * t * t * (t * (t * vf(6.f) - vf(15.f)) + vf(10.f)); };
  auto dfad = [](vf t) { vf q = t * (t - vf(1.f)); return vf(30.f) * q * q; };
  vf u = fade(x), v = fade(y), w = fade(z), du = dfad(x), dv = dfad(y);
  vi a00 = hx0 + hy0, a10 = hx1 + hy0, a01 = hx0 + hy1, a11 = hx1 + hy1;
  auto kose = [](vi h, vf X, vf Y, vf Z, vf& g1, vf& g2) {
    __m512i i = _mm512_srli_epi32(h.v, 28);
    g1 = _mm512_permutexvar_ps(i, _mm512_load_ps(GX)); g2 = _mm512_permutexvar_ps(i, _mm512_load_ps(GY));
    vf g3 = _mm512_permutexvar_ps(i, _mm512_load_ps(GZ)); return g1 * X + g2 * Y + g3 * Z;
  };
  vf n[8], a[8], b[8];
  n[0] = kose(mixh(a00 ^ hz0), x, y, z, a[0], b[0]); n[1] = kose(mixh(a10 ^ hz0), x1, y, z, a[1], b[1]);
  n[2] = kose(mixh(a01 ^ hz0), x, y1, z, a[2], b[2]); n[3] = kose(mixh(a11 ^ hz0), x1, y1, z, a[3], b[3]);
  n[4] = kose(mixh(a00 ^ hz1), x, y, z1, a[4], b[4]); n[5] = kose(mixh(a10 ^ hz1), x1, y, z1, a[5], b[5]);
  n[6] = kose(mixh(a01 ^ hz1), x, y1, z1, a[6], b[6]); n[7] = kose(mixh(a11 ^ hz1), x1, y1, z1, a[7], b[7]);
  auto uc = [&](const vf* q) { return mix(mix(mix(q[0], q[1], u), mix(q[2], q[3], u), v), mix(mix(q[4], q[5], u), mix(q[6], q[7], u), v), w); };
  ox = uc(a) + du * mix(mix(n[1] - n[0], n[3] - n[2], v), mix(n[5] - n[4], n[7] - n[6], v), w);
  oy = uc(b) + dv * mix(mix(n[2] - n[0], n[3] - n[1], u), mix(n[6] - n[4], n[7] - n[5], u), w);
  return uc(n);
}
