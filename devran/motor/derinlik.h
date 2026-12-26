// Duran bir sahnenin düz uzaydaki derinliği (Embree). Kabinin ara kareleri bununla, her noktanın gerçek yerinden kurulur.
#pragma once
#include <embree4/rtcore.h>
static std::vector<RTCScene> DUZ;
extern "C" int dv_duz_kur(const float* V, int nv, const int* F, int nf) {
    RTCDevice d = rtcNewDevice("threads=1"); RTCScene s = rtcNewScene(d); RTCGeometry g = rtcNewGeometry(d, RTC_GEOMETRY_TYPE_TRIANGLE);
    memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nv), V, (size_t)nv * 12); memcpy(rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nf), F, (size_t)nf * 12);
    rtcCommitGeometry(g); rtcAttachGeometry(s, g); rtcReleaseGeometry(g); rtcSetSceneFlags(s, RTC_SCENE_FLAG_ROBUST); rtcCommitScene(s); DUZ.push_back(s); return (int)DUZ.size() - 1;
}
// o: göz; ax: satırları sağ, yukarı, ileri; k: odak uzaklığı (piksel). Z: ileri doğrultudaki uzaklık, boşlukta 1e6
extern "C" void dv_duz_derinlik(int no, const double* o, const double* ax, double k, int W, int H, float* Z) {
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        double a = (x + .5 - W * .5) / k, b = (H * .5 - y - .5) / k; RTCRayHit r; memset(&r, 0, sizeof r);
        r.ray.org_x = o[0]; r.ray.org_y = o[1]; r.ray.org_z = o[2]; r.ray.dir_x = a * ax[0] + b * ax[3] + ax[6]; r.ray.dir_y = a * ax[1] + b * ax[4] + ax[7]; r.ray.dir_z = a * ax[2] + b * ax[5] + ax[8];
        r.ray.tnear = .02f; r.ray.tfar = 1e6f; r.ray.mask = -1; r.hit.geomID = RTC_INVALID_GEOMETRY_ID; rtcIntersect1(DUZ[no], &r); Z[y * W + x] = r.ray.tfar;
    }
}
