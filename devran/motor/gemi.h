// DEVRAN'ın kendisi, eğri uzayda: jeodezik parçaları Embree ile gemi örgüsüne çarptırılır.
// Işık, geminin bulunduğu noktadan çekilmiş 360 derecelik haritadan parlaklığa göre örneklenir; gölge ışınları gemi içinde düzdür.
#pragma once
#include <embree4/rtcore.h>
#include <vector>
#include <cmath>
#include <algorithm>

struct GemiYuz { float a[3], e[3], metal, puruz; };
struct GemiParca { RTCScene s = nullptr; std::vector<GemiYuz> y; };
static RTCDevice GDEV = nullptr; static GemiParca GP[2]; static float GYARI = 1.f;      // 0: döner kısım, 1: gövde
struct GemiHal { bool var = false; float p[3], R[9], ca, sa, s, isik[3], ort, par; };
static std::vector<float> GE[4]; static int GEW[4], GEH[4]; static std::vector<float> GCDF; static double GTOP = 0;

extern "C" void dv_gemi_yukle(int k, const float* V, int nv, const unsigned* F, int nf, const float* A) {
  if (!GDEV) GDEV = rtcNewDevice(nullptr);
  if (GP[k].s) rtcReleaseScene(GP[k].s);
  if (!k) GYARI = 1.f; for (int i = 0; i < nv; i++) GYARI = std::max(GYARI, sqrtf(V[i*3]*V[i*3] + V[i*3+1]*V[i*3+1] + V[i*3+2]*V[i*3+2]) + .1f);
  RTCScene s = rtcNewScene(GDEV); rtcSetSceneFlags(s, RTC_SCENE_FLAG_ROBUST); RTCGeometry g = rtcNewGeometry(GDEV, RTC_GEOMETRY_TYPE_TRIANGLE);
  memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nv), V, 12ul * nv); memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nf), F, 12ul * nf);
  rtcCommitGeometry(g); rtcAttachGeometry(s, g); rtcReleaseGeometry(g); rtcCommitScene(s); GP[k].s = s; GP[k].y.resize(nf); memcpy(GP[k].y.data(), A, sizeof(GemiYuz) * nf);
}

extern "C" void dv_gemi_isik(const float* e, int w, int h) {      // e: h x w x 4, eşdikdörtgen (üst satır +z)
  for (int m = 0; m < 4; m++) {
    int W = w >> m, H = h >> m; GEW[m] = W; GEH[m] = H; GE[m].assign((size_t)W * H * 3, 0.f);
    if (!m) { for (int i = 0; i < w * h; i++) for (int c = 0; c < 3; c++) GE[0][i * 3 + c] = std::min(e[i * 4 + c], 60.f); continue; }
    const auto& a = GE[m - 1]; int aw = GEW[m - 1]; for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) for (int c = 0; c < 3; c++) GE[m][((size_t)j * W + i) * 3 + c] = .25f * (a[((size_t)(2*j) * aw + 2*i) * 3 + c] + a[((size_t)(2*j) * aw + 2*i+1) * 3 + c] + a[((size_t)(2*j+1) * aw + 2*i) * 3 + c] + a[((size_t)(2*j+1) * aw + 2*i+1) * 3 + c]);
  }
  int W = GEW[1], H = GEH[1]; GCDF.resize((size_t)W * H); GTOP = 0;
  for (int j = 0; j < H; j++) { double st = sin((j + .5) * M_PI / H); for (int i = 0; i < W; i++) { const float* q = &GE[1][((size_t)j * W + i) * 3]; GTOP += (q[0] * .3 + q[1] * .59 + q[2] * .11 + 1e-5) * st; GCDF[(size_t)j * W + i] = (float)GTOP; } }
}

static inline void gemi_harita(const float* d, int m, float* o) {
  int W = GEW[m], H = GEH[m]; float u = (.5f - atan2f(d[1], d[0]) / (2 * (float)M_PI)) * W - .5f, v = (.5f - asinf(std::max(-1.f, std::min(1.f, d[2]))) / (float)M_PI) * H - .5f; int i = (int)floorf(u), j = (int)floorf(v); float a = u - i, b = v - j;
  int i0 = ((i % W) + W) % W, i1 = (i0 + 1) % W, j0 = std::min(std::max(j, 0), H - 1), j1 = std::min(std::max(j + 1, 0), H - 1); const float* q = GE[m].data();
  for (int c = 0; c < 3; c++) o[c] = (q[((size_t)j0 * W + i0) * 3 + c] * (1 - a) + q[((size_t)j0 * W + i1) * 3 + c] * a) * (1 - b) + (q[((size_t)j1 * W + i0) * 3 + c] * (1 - a) + q[((size_t)j1 * W + i1) * 3 + c] * a) * b;
}

static inline void yerele(const GemiHal& g, const float* w, float* l) { for (int k = 0; k < 3; k++) l[k] = g.R[k] * w[0] + g.R[3 + k] * w[1] + g.R[6 + k] * w[2]; }
static inline void don_i(const GemiHal& g, float* l) { float y = l[1] * g.ca + l[2] * g.sa, z = -l[1] * g.sa + l[2] * g.ca; l[1] = y; l[2] = z; }     // çemberin dönüşünü geri al
static inline void don_d(const GemiHal& g, float* l) { float y = l[1] * g.ca - l[2] * g.sa, z = l[1] * g.sa + l[2] * g.ca; l[1] = y; l[2] = z; }

static inline bool gemi_golge(const GemiHal& g, const float* o, const float* d) {      // yerel, metre
  for (int k = 0; k < 2; k++) if (GP[k].s) {
    float a[3] = {o[0], o[1], o[2]}, b[3] = {d[0], d[1], d[2]}; if (!k) { don_i(g, a); don_i(g, b); }
    RTCRay r; r.org_x = a[0]; r.org_y = a[1]; r.org_z = a[2]; r.dir_x = b[0]; r.dir_y = b[1]; r.dir_z = b[2]; r.tnear = .03f; r.tfar = 400.f; r.mask = -1; r.flags = 0; r.time = 0; rtcOccluded1(GP[k].s, &r); if (r.tfar < 0) return true;
  }
  return false;
}

// a -> b doğru parçası (dünya, M). Çarparsa parçadaki yerini (0..1) ve ışınımı verir, yoksa 2.
static float gemi_vur(const GemiHal& g, const float* a, const float* b, uint32_t tohum, float* L) {
  float o[3], d[3], w[3]; for (int k = 0; k < 3; k++) w[k] = (a[k] - g.p[k]) / g.s; yerele(g, w, o); for (int k = 0; k < 3; k++) w[k] = (b[k] - a[k]) / g.s; yerele(g, w, d);
  { float dd = d[0]*d[0] + d[1]*d[1] + d[2]*d[2], t = std::min(1.f, std::max(0.f, -(o[0]*d[0] + o[1]*d[1] + o[2]*d[2]) / std::max(dd, 1e-20f))), e = 0; for (int k = 0; k < 3; k++) { float q = o[k] + d[k] * t; e += q * q; } if (e > GYARI * GYARI) return 2.f; }
  float en = 1.f, n[3] = {0, 0, 1}; int kp = -1; unsigned id = 0;
  for (int k = 0; k < 2; k++) if (GP[k].s) {
    float p[3] = {o[0], o[1], o[2]}, q[3] = {d[0], d[1], d[2]}; if (!k) { don_i(g, p); don_i(g, q); }
    RTCRayHit r; r.ray.org_x = p[0]; r.ray.org_y = p[1]; r.ray.org_z = p[2]; r.ray.dir_x = q[0]; r.ray.dir_y = q[1]; r.ray.dir_z = q[2]; r.ray.tnear = 0; r.ray.tfar = en; r.ray.mask = -1; r.ray.flags = 0; r.ray.time = 0; r.hit.geomID = RTC_INVALID_GEOMETRY_ID; r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(GP[k].s, &r); if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID) continue;
    en = r.ray.tfar; kp = k; id = r.hit.primID; n[0] = r.hit.Ng_x; n[1] = r.hit.Ng_y; n[2] = r.hit.Ng_z; if (!k) don_d(g, n);
  }
  if (kp < 0) return 2.f;
  const GemiYuz& y = GP[kp].y[id]; float ln = 1.f / sqrtf(n[0]*n[0] + n[1]*n[1] + n[2]*n[2] + 1e-20f), ld = 1.f / sqrtf(d[0]*d[0] + d[1]*d[1] + d[2]*d[2] + 1e-20f), v[3], nd = 0; for (int k = 0; k < 3; k++) { n[k] *= ln; v[k] = d[k] * ld; nd += n[k] * v[k]; } if (nd > 0) { nd = -nd; for (int k = 0; k < 3; k++) n[k] = -n[k]; }
  float x[3]; for (int k = 0; k < 3; k++) x[k] = o[k] + d[k] * en + n[k] * .02f; auto dunya = [&](const float* l, float* w) { for (int k = 0; k < 3; k++) w[k] = g.R[k * 3] * l[0] + g.R[k * 3 + 1] * l[1] + g.R[k * 3 + 2] * l[2]; };
  float D[3] = {0, 0, 0}, S[3] = {0, 0, 0}; uint32_t h = tohum; h ^= h >> 16; h *= 0x85ebca6bu; h ^= h >> 13; h *= 0xc2b2ae35u; h ^= h >> 16; h |= 1u; auto rs = [&]() { h ^= h << 13; h ^= h >> 17; h ^= h << 5; return (h >> 8) * (1.f / 16777216.f); };
  const int NS = 5, W = GEW[1], H = GEH[1];
  if (GTOP > 0) for (int i = 0; i < NS; i++) {
    float u = (i + rs()) / NS * (float)GTOP; int c = (int)(std::lower_bound(GCDF.begin(), GCDF.end(), u) - GCDF.begin()); c = std::min(c, W * H - 1); int pj = c / W, pi = c % W; float th = (pj + rs()) * (float)M_PI / H, ph = (.5f - (pi + rs()) / W) * 2 * (float)M_PI, st = sinf(th), dw[3] = {st * cosf(ph), st * sinf(ph), cosf(th)}, l[3]; yerele(g, dw, l);
    float cs = n[0]*l[0] + n[1]*l[1] + n[2]*l[2]; if (cs <= 0 || gemi_golge(g, x, l)) continue;
    const float* q = &GE[1][(size_t)c * 3]; float lum = q[0] * .3f + q[1] * .59f + q[2] * .11f + 1e-5f, k = (float)(GTOP * (M_PI / H) * (2 * M_PI / W)) / lum / NS;      // 1 / pdf; sin(th) sadeleşir
    float hx[3], hl = 0; for (int e = 0; e < 3; e++) { hx[e] = l[e] - v[e]; hl += hx[e] * hx[e]; } hl = 1.f / sqrtf(hl + 1e-12f); float nh = std::max(0.f, (n[0]*hx[0] + n[1]*hx[1] + n[2]*hx[2]) * hl), a2 = std::max(.02f, y.puruz * y.puruz); a2 *= a2; float de = nh * nh * (a2 - 1) + 1, dg = std::min(40.f, a2 / ((float)M_PI * de * de)) * .25f / std::max(.08f, cs * .5f - nd * .5f);
    for (int e = 0; e < 3; e++) { D[e] += q[e] * k * cs; S[e] += q[e] * k * cs * dg; }
  }
  { float r[3], w2[3], e[3], e2[3]; for (int k = 0; k < 3; k++) r[k] = v[k] - 2 * nd * n[k]; dunya(r, w2); int m = y.puruz > .45f ? 3 : y.puruz > .22f ? 2 : 1; gemi_harita(w2, m, e); if (gemi_golge(g, x, r)) e[0] = e[1] = e[2] = 0.f; dunya(n, w2); gemi_harita(w2, 3, e2);
    float f = .04f + .96f * powf(1 + nd, 5.f) * (1 - y.puruz); for (int k = 0; k < 3; k++) { float F0 = y.metal * y.a[k] + (1 - y.metal) * f; L[k] = ((1 - y.metal) * y.a[k] * (D[k] / (float)M_PI + e2[k] * .12f * g.ort) + F0 * (S[k] + e[k] * .35f)) * g.ort + y.e[k] * g.par; L[k] *= g.isik[k]; } }
  return en;
}
