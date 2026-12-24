// Kare üretici: birincil ızgara -> gökyüzü -> uyarlamalı kenar yumuşatma -> yıldızları ışın demeti alanına göre saçma
#include <vector>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <omp.h>
#include "kerr_ispc.h"
using namespace ispc;
typedef std::vector<float> VF;

static inline float rnd(uint32_t a, uint32_t b, uint32_t c) {
    uint32_t h = a*0x8da6b343u ^ b*0xd8163841u ^ c*0xcb1ab31fu; h ^= h>>16; h *= 0x7feb352du; h ^= h>>15; h *= 0x846ca68bu; h ^= h>>16;
    return (h & 0xffffff) / 16777216.0f;
}
// Interleaved gradient noise: göze mavi gürültü gibi gelen titreme
static inline float ign(float x, float y) { float v = 52.9829189f*fmodf(0.06711056f*x + 0.00583715f*y, 1.0f); return v - floorf(v); }

struct Buf { VF px, py, ju, jn, rgb, tr, dx, dy, dz, gs, turn, lod; std::vector<int> st;
    void size(size_t n) { px.resize(n); py.resize(n); ju.resize(n); jn.resize(n); rgb.resize(3*n); tr.resize(n); dx.resize(n); dy.resize(n); dz.resize(n); gs.resize(n); turn.resize(n); lod.resize(n); st.resize(n);} };

static void trace_all(const Params &P, const float *vel, const float *bb, Buf &b, size_t n) {
    const int CH = 512;
    #pragma omp parallel for schedule(dynamic,1)
    for (long c = 0; c < (long)((n+CH-1)/CH); c++) {
        size_t o = c*CH; int m = (int)std::min((size_t)CH, n-o);
        kerr_trace((Params*)&P, vel, bb, m, &b.px[o], &b.py[o], &b.ju[o], &b.jn[o], &b.rgb[3*o], &b.tr[o], &b.dx[o], &b.dy[o], &b.dz[o], &b.gs[o], &b.turn[o], &b.st[o]);
    }
}
static void sky_all(const Params &P, const float *const *mips, Buf &b, size_t n) {
    const int CH = 4096;
    #pragma omp parallel for schedule(dynamic,1)
    for (long c = 0; c < (long)((n+CH-1)/CH); c++) {
        size_t o = c*CH; int m = (int)std::min((size_t)CH, n-o);
        kerr_sky((Params*)&P, m, &b.dx[o], &b.dy[o], &b.dz[o], &b.gs[o], &b.lod[o], &b.tr[o], (const float**)mips, &b.rgb[3*o]);
    }
}

extern "C" int kerr_params_size() { return (int)sizeof(Params); }

// stars: n x 6 (yön xyz, akı rgb), (z,lon) hücrelerine göre sıralı; cell: (NZ*NL+1) başlangıç dizini
extern "C" void kerr_frame(const Params *Pp, const float *vel, const float *bb, const float *const *mips,
                           const float *stars, const int *cell, int NZ, int NL, float stargain, float magcap,
                           int aa, float aathr, int seed, float *out /*W*H*4*/, float *aux /*W*H*4 veya null*/, int *stats)
{
    const Params &P = *Pp; const int W = P.W, H = P.H; const size_t N = (size_t)W*H;
    // 4x4 blok sırası (SIMD tutarlılığı)
    std::vector<int> ord(N), inv(N); size_t k = 0;
    for (int by = 0; by < H; by += 4) for (int bx = 0; bx < W; bx += 4)
        for (int y = by; y < std::min(by+4,H); y++) for (int x = bx; x < std::min(bx+4,W); x++) { ord[k] = y*W+x; inv[y*W+x] = k; k++; }
    Buf b; b.size(N);
    #pragma omp parallel for
    for (long i = 0; i < (long)N; i++) { int p = ord[i]; int x = p%W, y = p/W;
        b.px[i] = x+0.5f; b.py[i] = y+0.5f; b.ju[i] = 0.5f; b.jn[i] = ign(x + 5.588238f*(seed%64), y + 5.588238f*(seed%64)); }
    trace_all(P, vel, bb, b, N);
    // gökyüzü LOD: komşu yön farkı
    const float texel = 2*M_PI/P.skyW;
    VF om(N, 0.0f);
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int p = y*W+x, i = inv[p]; int px = inv[y*W + (x+1<W?x+1:x-1)], py = inv[(y+1<H?y+1:y-1)*W + x];
        float s = 1e-4f;
        if (b.gs[i] > 0) {
            float dmax = 0, dmin = 1e9;
            for (int q : {px, py}) if (b.gs[q] > 0) { float a = b.dx[i]-b.dx[q], c = b.dy[i]-b.dy[q], d = b.dz[i]-b.dz[q]; float l = std::sqrt(a*a+c*c+d*d); dmax = std::max(dmax,l); dmin = std::min(dmin,l); }
            if (dmax > 0) s = std::sqrt(dmax*std::max(dmin, dmax*0.12f)); else s = 0.3f;
        }
        om[p] = s; b.lod[i] = std::max(0.0f, std::log2(s/texel) + 0.25f);
    }
    VF pure = b.rgb;                        // yalnız disk
    sky_all(P, mips, b, N);
    std::vector<int> cnt(N, 1);
    VF acc(3*N), at(N);
    #pragma omp parallel for
    for (long i = 0; i < (long)N; i++) { int p = ord[i]; for (int c=0;c<3;c++) acc[3*p+c] = b.rgb[3*i+c]; at[p] = b.tr[i]; }
    long nst = 0; for (size_t i = 0; i < N; i++) nst += b.st[i];
    size_t naa = 0;
    if (aa > 0) {
        VF L(N);
        #pragma omp parallel for
        for (long p = 0; p < (long)N; p++) { float l = 0.25f*acc[3*p] + 0.6f*acc[3*p+1] + 0.15f*acc[3*p+2]; L[p] = std::pow(l/(l+0.6f), 0.6f); }
        std::vector<int> lst; lst.reserve(N/2);
        for (int by = 0; by < H; by += 4) for (int bx = 0; bx < W; bx += 4)
          for (int y = by; y < std::min(by+4,H); y++) for (int x = bx; x < std::min(bx+4,W); x++) {
            int p = y*W+x; float mn = 1e9, mx = -1e9; bool f = false; bool e0 = b.gs[inv[p]] > 0;
            for (int j=-1;j<=1;j++) for (int q=-1;q<=1;q++) { int X = x+q, Y = y+j; if (X<0||Y<0||X>=W||Y>=H) continue; int r = Y*W+X; mn = std::min(mn,L[r]); mx = std::max(mx,L[r]); if ((b.gs[inv[r]]>0) != e0 && (at[r]>0.01f || at[p]>0.01f)) f = true; }
            if (f || mx-mn > aathr) lst.push_back(p);
        }
        naa = lst.size(); Buf a; size_t M = naa*aa; a.size(M);
        if (M) {
            #pragma omp parallel for
            for (long i = 0; i < (long)naa; i++) for (int s = 0; s < aa; s++) {
                // aynı pikselin örnekleri yan yana: SIMD için tutarlı
                size_t o = (size_t)i*aa+s; int p = lst[i], x = p%W, y = p/W;
                float r1 = rnd(p, s*3+1, seed), r2 = rnd(p, s*3+2, seed);
                // R2 dizisi + piksel kaydırma
                float qx = std::fmod(0.7548776662f*(s+1) + rnd(p,7,seed), 1.0f), qy = std::fmod(0.5698402910f*(s+1) + rnd(p,8,seed), 1.0f);
                (void)r1;
                a.px[o] = x + qx; a.py[o] = y + qy;
                a.ju[o] = (std::fmod(s*0.61803f + rnd(p,9,seed),1.0f)); a.jn[o] = std::fmod((s+r2)/aa,1.0f);
                a.lod[o] = b.lod[inv[p]];
            }
            trace_all(P, vel, bb, a, M); sky_all(P, mips, a, M);
            for (size_t i = 0; i < M; i++) nst += a.st[i];
            #pragma omp parallel for
            for (long i = 0; i < (long)naa; i++) { int p = lst[i]; float r[3] = {acc[3*p],acc[3*p+1],acc[3*p+2]}, t = at[p];
                // ateş böceklerini bastıran ağırlıklı ortalama
                float ws = 0, sr[3] = {0,0,0};
                auto add = [&](const float *c){ float l = std::max(c[0],std::max(c[1],c[2])); float w = 1.0f/(1.0f+0.25f*l); ws += w; for(int q=0;q<3;q++) sr[q]+=w*c[q]; };
                add(r); for (int s = 0; s < aa; s++) { size_t o = (size_t)i*aa+s; add(&a.rgb[3*o]); t += a.tr[o]; }
                for (int q=0;q<3;q++) acc[3*p+q] = sr[q]/ws; at[p] = t/(aa+1); }
        }
    }
    // yıldızlar
    size_t nspl = 0;
    if (stars && !P.pano) {
        struct Spl { float x, y, r, g, b; }; std::vector<std::vector<Spl>> all(omp_get_max_threads());
        const float pixsr = (2*P.tanx/W)*(2*P.tany/H);
        #pragma omp parallel
        { auto &lst = all[omp_get_thread_num()];
        #pragma omp for schedule(dynamic,8)
        for (int y = 0; y < H-1; y++) for (int x = 0; x < W-1; x++) {
            int c[4] = {inv[y*W+x], inv[y*W+x+1], inv[(y+1)*W+x], inv[(y+1)*W+x+1]};
            float tmean = 0; bool ok = true; for (int q : c) { if (b.gs[q] <= 0) ok = false; tmean += b.tr[q]*0.25f; }
            if (!ok || tmean < 0.003f) continue;
            for (int tri = 0; tri < 2; tri++) {
                int ia = tri?c[3]:c[0], ib = c[1], ic = c[2];
                float A[3]={b.dx[ia],b.dy[ia],b.dz[ia]}, B[3]={b.dx[ib],b.dy[ib],b.dz[ib]}, C[3]={b.dx[ic],b.dy[ic],b.dz[ic]};
                float e1[3], e2[3]; for(int q=0;q<3;q++){e1[q]=B[q]-A[q]; e2[q]=C[q]-A[q];}
                float l1=e1[0]*e1[0]+e1[1]*e1[1]+e1[2]*e1[2], l2=e2[0]*e2[0]+e2[1]*e2[1]+e2[2]*e2[2];
                if (l1 > 0.04f || l2 > 0.04f) continue;
                float n[3]={e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0]};
                float area = 0.5f*std::sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]); if (area < 1e-14f) continue;
                float zmn=std::min(A[2],std::min(B[2],C[2])), zmx=std::max(A[2],std::max(B[2],C[2]));
                float la=std::atan2(A[1],A[0]), lb=std::atan2(B[1],B[0]), lc=std::atan2(C[1],C[0]);
                auto wr=[&](float l){ if(l-la>M_PI) l-=2*M_PI; if(l-la<-M_PI) l+=2*M_PI; return l; }; lb=wr(lb); lc=wr(lc);
                float lmn=std::min(la,std::min(lb,lc)), lmx=std::max(la,std::max(lb,lc));
                int z0=std::clamp((int)((zmn*0.5f+0.5f)*NZ),0,NZ-1), z1=std::clamp((int)((zmx*0.5f+0.5f)*NZ),0,NZ-1);
                int c0=(int)std::floor((lmn/(2*M_PI)+0.5f)*NL), c1=(int)std::floor((lmx/(2*M_PI)+0.5f)*NL);
                if ((long)(c1-c0+1)*(z1-z0+1) > 20000) continue;
                // ters matris (A,B,C sütunları)
                float det=A[0]*(B[1]*C[2]-B[2]*C[1])-B[0]*(A[1]*C[2]-A[2]*C[1])+C[0]*(A[1]*B[2]-A[2]*B[1]);
                double dA[3]={A[0],A[1],A[2]}, dn[3]; for(int q=0;q<3;q++) dn[q]=n[q]; (void)det;
                double nn=dn[0]*dn[0]+dn[1]*dn[1]+dn[2]*dn[2], dA_n=dA[0]*dn[0]+dA[1]*dn[1]+dA[2]*dn[2];
                for (int zz=z0; zz<=z1; zz++) for (int cc=c0; cc<=c1; cc++) {
                    int cw=((cc%NL)+NL)%NL; int s0=cell[zz*NL+cw], s1=cell[zz*NL+cw+1];
                    for (int s=s0; s<s1; s++) { const float *st=stars+6*s;
                        double sn=st[0]*dn[0]+st[1]*dn[1]+st[2]*dn[2]; double t=dA_n/sn; if(!(t>0.5&&t<2)) continue;
                        double w[3]; for(int q=0;q<3;q++) w[q]=st[q]*t-dA[q];
                        double g1=((w[1]*e2[2]-w[2]*e2[1])*dn[0]+(w[2]*e2[0]-w[0]*e2[2])*dn[1]+(w[0]*e2[1]-w[1]*e2[0])*dn[2])/nn;
                        double g2=((e1[1]*w[2]-e1[2]*w[1])*dn[0]+(e1[2]*w[0]-e1[0]*w[2])*dn[1]+(e1[0]*w[1]-e1[1]*w[0])*dn[2])/nn;
                        if (g1<0||g2<0||g1+g2>=1) continue;
                        float X = tri ? (x+1.5f)*(1-g1-g2)+(x+1.5f)*g1+(x+0.5f)*g2 : (x+0.5f)+g1;
                        float Y = tri ? (y+1.5f)*(1-g1-g2)+(y+0.5f)*g1+(y+1.5f)*g2 : (y+0.5f)+g2;
                        float mag=std::min(0.5f*pixsr/area, magcap);
                        float g=b.gs[ia]*(1-g1-g2)+b.gs[ib]*g1+b.gs[ic]*g2;
                        float gg=std::min(std::pow(g,4.0f), 60.0f+6*g)*mag*tmean*stargain; float sh=std::clamp(std::log(g),-1.5f,1.8f);
                        lst.push_back({X,Y,st[3]*gg*std::exp(-0.55f*sh),st[4]*gg,st[5]*gg*std::exp(0.75f*sh)});
                    } }
            } } }
        for (auto &l : all) { nspl += l.size(); for (auto &s : l) {
            int cx=(int)std::floor(s.x), cy=(int)std::floor(s.y); float w[25], sw=0; int q=0;
            for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++){ float ddx=cx+i+0.5f-s.x, ddy=cy+j+0.5f-s.y; float v=std::exp(-(ddx*ddx+ddy*ddy)/(2*0.62f*0.62f)); w[q++]=v; sw+=v; }
            q=0; for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++,q++){ int X=cx+i,Y=cy+j; if(X<0||Y<0||X>=W||Y>=H) continue; float v=w[q]/sw; float *o=&acc[3*(Y*W+X)]; o[0]+=v*s.r; o[1]+=v*s.g; o[2]+=v*s.b; }
        } }
    }
    #pragma omp parallel for
    for (long p = 0; p < (long)N; p++) { out[4*p]=acc[3*p]; out[4*p+1]=acc[3*p+1]; out[4*p+2]=acc[3*p+2]; out[4*p+3]=1; }
    if (aux) for (size_t p = 0; p < N; p++) { int i=inv[p]; aux[4*p]=b.dx[i]; aux[4*p+1]=b.dy[i]; aux[4*p+2]=b.dz[i]; aux[4*p+3]=b.gs[i]>0? b.gs[i] : -1; }
    if (stats) { stats[0]=(int)naa; stats[1]=(int)(nst/N); stats[2]=(int)nspl; }
}
