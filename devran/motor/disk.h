// Disk: gazın üç boyutlu yoğunluk alanı. Her hacim öğesinin geçmişi, Kepler dönmesi ve girdaplar içinde
// geriye doğru izlenir; başlangıçtaki düzensiz bulut böylece gerçek bir akışkandaki gibi uzar, katlanır, tel tel olur.
// Ardından içeriden gelen ışığın gölgesi süpürme ile hesaplanır. Koordinatlar: φ (tur), v = ln r, w = z / H(r).
#pragma once
#include "simd.h"
#include <omp.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

struct Hacim {                      // bir ayrıntı düzeyi: tüm disk ya da kameranın geçeceği bölge
  int nu = 0, nv = 0, nw = 0;       // φ, ln r, w
  float u0 = 0, u1 = 1, v0 = 0, v1 = 1, wm = 3; bool tam = true;
  std::vector<uint32_t> d;          // gaz | toz << 8 | ısı << 16 | ışık << 24
  size_t yer(int u, int v, int w) const { return ((size_t)v * nu + u) * nw + w; }
};
struct DiskAyar {
  float spin, rin, rout, hr, flare;
  float yas;          // T: akışın toplam süresi (M)
  float gird;         // girdapların gücü
  float bukum;        // başlangıç dokusunun sarmal eğimi
  float karsit;       // yoğunluk karşıtlığı
  float toz;          // toz miktarı
  int tohum;
};

SI vf omegaK(vf r, float a) { return rcp(r * vsqrt(r) + vf(a)); }
SI vf yukseklik(const DiskAyar& D, vf r) { return vf(D.hr) * r * vpow(r * vf(1.f / D.rin), D.flare); }

static const float TAU = 6.28318531f;
SI vf yasEgri(const DiskAyar& D, vf r) { return vpow(omegaK(r, D.spin) * vf(58.f), -0.40f); }           // r ~ 15 M'de 1
static const int NGIR = 5;
static const int GIR_P[NGIR] = {14, 30, 64, 136, 290};         // girdap ölçekleri: çember boyunca hücre sayısı

// (φ [rad], v, w) noktasını T kadar geriye taşı
SI void geriye(const DiskAyar& D, vf& ph, vf& V, vf& W, int adim, int noct, vf izin) {
  const vf ye = yasEgri(D, vexp(V)), hsr = vf(D.hr) * vpow(vexp(V) * vf(1.f / D.rin), D.flare);
  for (int n = 0; n < adim; n++) {
    // zaman adımları yakın geçmişte sık, uzakta seyrek
    float s0 = (float)n / adim, s1 = (float)(n + 1) / adim; s0 = powf(s0, 1.35f); s1 = powf(s1, 1.35f); float h = (s1 - s0) * D.yas; vf hz = vf(h) * ye, tm = vf(s0 * D.yas + 0.5f * h) * ye;
    vf r = vexp(V), Om = omegaK(r, D.spin);
    vf dph = 0.f, dV = 0.f, dW = 0.f;
    for (int k = 0; k < noct; k++) {
      float P = GIR_P[k], lam = TAU / P, hk = lam * 1.15f, amp = D.gird * lam * powf((float)P / GIR_P[0], 0.16f);
      for (int s = 0; s < 2; s++) {
        vf q = V * vf(1.f / hk) + vf(0.5f * s), fi = vfloor(q), fr = q - fi, Vc = (fi + vf(0.5f - 0.5f * s)) * vf(hk);
        vf x = fr - vf(0.5f);                                 // satır merkezinden uzaklık: -0.5..0.5
        vf c = vf(1.f) - vf(4.f) * x * x, ag = c * c, dag = vf(-16.f) * x * c;       // ağırlık ve türevi (hücre birimi)
        vf Oc = omegaK(vexp(Vc), D.spin);
        vf pn = (ph + Oc * tm) * vf(1.f / TAU); pn = pn - vfloor(pn);           // girdaplar kendi satırlarının hızıyla döner
        vi seed = toint(fi) * vi(7919) + vi(D.tohum * 131 + k * 1009 + s * 353);
        vf gx, gy; vf nn = pgrad(pn * vf(P), fr * vf(1.15f) , W * hsr * vf(P / TAU * 2.6f) + Oc * tm * vf(0.42f * powf(P / GIR_P[0], 0.30f)) + rnd(seed) * vf(64.f), vi((int)P), seed, gx, gy);
        gy = gy * vf(1.15f);
        // ψ = ag·n;  φ' = ∂ψ/∂v,  v' = -∂ψ/∂φ
        dph += vf(amp) * (ag * gy + dag * nn); dV -= vf(amp) * ag * gx * vf(1.15f / 1.f); dW += vf(amp * 1.6f / D.hr * 0.30f) * ag * nn;
      }
    }
    // geriye: konum -= hız · dt (girdap hızları yerel dönme hızıyla ölçeklenir)
    ph = ph - (Om + izin * Om * dph) * hz; V = V - izin * Om * dV * hz; W = W - izin * Om * dW * hz;
    V = clamp(V, logf(D.rin * 0.45f), logf(D.rout * 1.6f));
  }
}

SI vf fbmP(vf ph, vf v, vf z, int P0, float K, int oct, float gain, vf cap, vi seed) {   // cap: temsil edilebilen en yüksek sıklık
  vf s = 0.f; float a = 1, f = 1; vf turn = ph * vf(1.f / TAU); turn = turn - vfloor(turn);
  for (int i = 0; i < oct; i++) {
    int P = (int)(P0 * f); vf l = sat(cap * vf(1.f / P) - vf(0.6f)); if (!(l > vf(0.f))) break;
    s += vf(a) * l * pnoise(turn * vf(P), v * vf(K * P / TAU), z * vf(P / TAU), P, seed + vi(i * 7919)); a *= gain; f *= 2;
  }
  return s;
}
SI vf sirtP(vf ph, vf v, vf z, int P0, float K, int oct, float gain, vf cap, vi seed) {
  vf s = 0.f, on = 1.f; float a = 1, f = 1; vf turn = ph * vf(1.f / TAU); turn = turn - vfloor(turn);
  for (int i = 0; i < oct; i++) {
    int P = (int)(P0 * f); vf l = sat(cap * vf(1.f / P) - vf(0.6f)); if (!(l > vf(0.f))) break;
    vf n = vf(1.f) - vabs(pnoise(turn * vf(P), v * vf(K * P / TAU), z * vf(P / TAU), P, seed + vi(i * 6151))) * vf(2.2f); n = vmax(n, 0.f); n = n * n;
    s += vf(a) * l * (n - vf(0.40f)) * on; on = sat(mix(vf(1.f), n * vf(1.8f), l)); a *= gain; f *= 2;
  }
  return s;
}

// (φ, v, w) noktasındaki gaz, toz ve ısı oynaması. ph, V, W: aynı öğenin T kadar önceki yeri
SI void doku(const DiskAyar& D, vf v0, vf w0, vf ph, vf V, vf W, float cozV, float cozU, vf& gaz, vf& toz, vf& isi) {
  vf r0 = vexp(v0), S = vf(1.5f * D.yas) * omegaK(r0, D.spin) * vf(0.6f) * yasEgri(D, r0);              // toplam burulma
  vf zz = W * vf(D.hr * 4.6f) * vpow(vexp(V) * vf(1.f / D.rin), D.flare);
  // burulma yarıçap yönündeki sıklığı S kat artırır; örgünün taşıyamayacağı ölçekler söner
  vf cap = vmin(vf(TAU / (2.1f * cozV)) * rsqrt(vf(1.f) + S * S * vf(0.55f)), vf(TAU / (2.1f * cozU)));
  vf ps = ph + vf(D.bukum) * V; vi sd(D.tohum * 977 + 5);
  vf buyuk = fbmP(ps, V, zz * vf(0.7f), 5, 1.4f, 4, 0.58f, cap, sd);
  vf orta = fbmP(ps, V + buyuk * vf(0.10f), zz, 24, 1.f, 8, 0.66f, cap, sd + vi(11));
  vf tel = sirtP(ps, V, zz, 16, 1.2f, 8, 0.64f, cap, sd + vi(23));
  vf seri = fbmP(ph * vf(0.f), v0 + (V - v0) * vf(0.7f), vf(0.37f), 40, 1.f, 6, 0.74f, vf(TAU / (2.1f * cozV)), sd + vi(37));       // halka halka bantlar
  vf x = (r0 - vf(D.rin)) * vf(1.f / (D.rout - D.rin)), dis = smooth(0.20f, 0.85f, x);                    // 0: iç kenar, 1: dış kenar
  // yüzeyin inip çıkması: dışta bulut kümeleri, içte pürüzsüz tabaka
  vf yuz = buyuk * (vf(0.40f) + vf(0.80f) * dis) + orta * (vf(0.35f) + vf(0.65f) * dis) + tel * vf(0.22f);
  vf kal = vf(0.50f) + vf(0.75f) * sat(vf(0.40f) + yuz), q = (w0 - buyuk * vf(0.55f) * dis) * rcp(kal), dik = vexp(-q * q * vf(1.15f));
  vf nn = buyuk * vf(0.9f) + orta * vf(1.45f) + tel * vf(1.35f) + seri * (vf(1.10f) - vf(0.55f) * dis), y = vexp(vf(D.karsit) * nn);
  // kenarda bulut yırtılır, tel tel dağılır
  vf ey = x + (buyuk * vf(-0.36f) + orta * vf(-0.22f) + tel * vf(-0.12f)), kenar = vf(1.f) - smooth(0.50f, 1.00f, ey), ic = smooth(-0.14f, 0.09f, x + tel * vf(0.03f) + seri * vf(0.02f));
  vf esik = mix(vf(0.24f), vf(0.62f), dis), dol = smooth(esik * vf(0.55f), esik * vf(2.0f), y * dik);        // dışta boşluklar daha çok
  gaz = y * dik * dol * kenar * ic;
  vf tn = fbmP(ps, V, zz + vf(9.3f), 9, 1.1f, 8, 0.66f, cap, sd + vi(53)) - buyuk * vf(0.25f) - tel * vf(0.40f);
  toz = vf(D.toz) * smooth(0.02f, 0.62f, tn + vf(0.18f) * dis) * vexp(-q * q * vf(0.60f)) * kenar * ic * (vf(0.22f) + dis);
  isi = clamp(tel * vf(0.60f) + orta * vf(0.50f) + seri * vf(0.45f) + buyuk * vf(0.25f), -1.f, 1.f);
}

static void pisir(const DiskAyar& D, Hacim& H, int adim, int ngir, float gazTavan, float tozTavan) {
  H.d.assign((size_t)H.nu * H.nv * H.nw, 0u);
  const float du = (H.u1 - H.u0) / H.nu * TAU, dv = (H.v1 - H.v0) / H.nv, dw = 2 * H.wm / (H.nw - 1);
#pragma omp parallel for schedule(dynamic, 1)
  for (int j = 0; j < H.nv; j++) {
    vf v0(H.v0 + (j + 0.5f) * dv);
    alignas(64) float g[16], t[16], s[16], uu[16];
    const int KK = 3, nk = (H.nw - 2) / KK + 2; std::vector<vf> yol(nk * 3);
    for (int i = 0; i < H.nu; i += 16) {
      for (int e = 0; e < 16; e++) uu[e] = (H.u0 * TAU) + (i + e + 0.5f) * du;
      vf ph0 = _mm512_load_ps(uu);
      for (int c = 0; c < nk; c++) { vf ph = ph0, V = v0, w0(-H.wm + c * KK * dw), W = w0; geriye(D, ph, V, W, adim, ngir, vf(1.f)); yol[c * 3] = ph; yol[c * 3 + 1] = V; yol[c * 3 + 2] = W - w0; }
      for (int k = 0; k < H.nw; k++) {
        int c = k / KK; vf f((k - c * KK) / (float)KK), w0(-H.wm + k * dw), ph = mix(yol[c * 3], yol[c * 3 + 3], f), V = mix(yol[c * 3 + 1], yol[c * 3 + 4], f), W = w0 + mix(yol[c * 3 + 2], yol[c * 3 + 5], f);
        vf G, T, S; doku(D, v0, w0, ph, V, W, dv, du, G, T, S);
        G = vsqrt(sat(G * vf(1.f / gazTavan))) * vf(255.f) + vf(0.5f); T = vsqrt(sat(T * vf(1.f / tozTavan))) * vf(255.f) + vf(0.5f); S = (S * vf(0.5f) + vf(0.5f)) * vf(255.f) + vf(0.5f);
        _mm512_store_ps(g, G.v); _mm512_store_ps(t, T.v); _mm512_store_ps(s, S.v);
        for (int e = 0; e < 16 && i + e < H.nu; e++) H.d[H.yer(i + e, j, k)] = (uint32_t)g[e] | (uint32_t)t[e] << 8 | (uint32_t)s[e] << 16;
      }
    }
  }
}

// İçten gelen ışık: parlak iç bölgeden (ve deliğin üstünde asılı duran bükülmüş yayından) çıkan ışınların yolu boyunca
// soğurma, içten dışa tek süpürmede toplanır. Üç yükseklikte kaynak: yumuşak kenarlı gölge.
static void isikla(const DiskAyar& D, Hacim& H, float kGaz, float kToz, float gazTavan, float tozTavan, const Hacim* dis) {
  const float dv = (H.v1 - H.v0) / H.nv, dw = 2 * H.wm / (H.nw - 1); const int NS = 3; const float hs[NS] = {1.6f, 4.2f, 9.0f}, ag[NS] = {0.40f, 0.36f, 0.24f};
#pragma omp parallel for schedule(dynamic, 8)
  for (int i = 0; i < H.nu; i++) {
    std::vector<float> tau(H.nw * NS, 0.f), yeni(H.nw * NS);
    if (dis) {                                   // bölge haritası: başlangıç gölgesi bütün diskten alınır
      float u = H.u0 + (i + 0.5f) / H.nu * (H.u1 - H.u0); u -= floorf(u); int iu = std::min(dis->nu - 1, (int)(u * dis->nu)), iv = std::max(0, std::min(dis->nv - 1, (int)((H.v0 - dis->v0) / (dis->v1 - dis->v0) * dis->nv)));
      for (int k = 0; k < H.nw; k++) { float w = -H.wm + k * dw; int kw = std::max(0, std::min(dis->nw - 1, (int)lroundf((w + dis->wm) / (2 * dis->wm) * (dis->nw - 1)))); float L = std::max(1e-3f, (dis->d[dis->yer(iu, iv, kw)] >> 24) / 255.f); L *= L; for (int s = 0; s < NS; s++) tau[k * NS + s] = -logf(L); }
    }
    for (int j = 0; j < H.nv; j++) {
      float v = H.v0 + (j + 0.5f) * dv, r = expf(v), HH = D.hr * r * powf(r / D.rin, D.flare);
      for (int k = 0; k < H.nw; k++) {
        float w = -H.wm + k * dw; uint32_t q = H.d[H.yer(i, j, k)]; float g = (q & 255) / 255.f, t = ((q >> 8) & 255) / 255.f; g = g * g * gazTavan; t = t * t * tozTavan;
        float sig = (kGaz * g + kToz * t) * dv / D.hr, L = 0;
        for (int s = 0; s < NS; s++) {
          float yon = w >= 0 ? 1.f : -1.f, w2 = w + yon * hs[s] / HH * dv - w * D.flare * dv, f = (w2 + H.wm) / dw, T0 = 0;
          if (f > 0 && f < H.nw - 1) { int a = (int)f; f -= a; T0 = tau[a * NS + s] * (1 - f) + tau[(a + 1) * NS + s] * f; }
          float T1 = T0 + sig; yeni[k * NS + s] = T1; L += ag[s] * (0.72f * expf(-T1) + 0.28f * expf(-0.22f * T1));      // çok kez saçılan ışık daha derine iner
        }
        H.d[H.yer(i, j, k)] = (q & 0x00ffffffu) | (uint32_t)(sqrtf(std::min(1.f, L)) * 255.f + 0.5f) << 24;
      }
      tau.swap(yeni);
    }
  }
}
