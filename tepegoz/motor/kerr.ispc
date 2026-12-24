// Tepegöz — Kerr uzay-zamanında ışın izleyici (Kerr-Schild kartezyen koordinatları, M = 1).
// Işınlar kameradan geriye doğru izlenir; koordinatlar olay ufkunda düzgün olduğu için kamera ufkun içinde de olabilir.

struct Params {
    float a;            // dönme
    float rplus;        // dış olay ufku
    float camA[3], camB[3];     // perde açılış/kapanış konumları
    float tetA[16], tetB[16];   // e0(u), e1(sağ), e2(yukarı), e3(ileri) — kontravaryant (t,x,y,z)
    float tA, tB;       // koordinat zamanı
    float tanx, tany;   // yarı görüş açısı tanjantları
    float shx, shy;     // mercek kaydırma
    int   W, H;
    int   pano;         // 1: 360° eşdikdörtgen
    float pixang;       // piksel açısı (LOD)
    // disk
    float rin, rout;    // parlak diskin iç/dış yarıçapı
    float h0;           // H/R
    float kappa;        // opaklık ölçeği
    float Tin;          // iç kenar sıcaklığı (K)
    float tslope;       // T ~ r^-tslope
    float gain;         // disk parlaklığı
    float beta;         // g^beta ışıma üssü
    float contrast;     // türbülans karşıtlığı
    float stream;       // iç boşluktaki akıntıların yoğunluğu
    float jet;          // kutup jeti
    float warp;         // dış diskin eğimi (tan) — Bardeen-Petterson bükülmesi
    float warpr;        // bükülmenin başladığı yarıçap
    float arms;         // sarmal kol gücü
    float tvar;         // sıcaklık dalgalanması
    float ipow;         // parlaklık ~ T^ipow (4 = fiziksel, düşük = pozlama sıkıştırması)
    float wb;           // kamera beyaz dengesi (sıcaklık çarpanı)
    float flash;        // iç ufuk parlaması
    float flashw;       // açısal genişliği
    float flashd[3];    // yönü (yerel: sağ, yukarı, ileri)
    float eps;          // adım ölçeği
    int   maxsteps;
    float resc;         // kaçış yarıçapı
    // tablolar
    int   nvel; float vel_r0, vel_dr;
    int   nbb;  float bb_l0, bb_dl;
    // gökyüzü
    int   skyW, skyH, skyL;
    float skygain;
    float ince;         // disk içi örnek sıklığı: kamera gaza yaklaşınca artar, yoksa ince doku kum gibi görünür
};

#ifndef PI
#define PI 3.14159265358979f
#endif

// ------------------------------------------------------------------ gürültü
static inline unsigned int hash3(int x, int y, int z) {
    unsigned int h = (unsigned int)x * 0x8da6b343u ^ (unsigned int)y * 0xd8163841u ^ (unsigned int)z * 0xcb1ab31fu;
    h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 13;
    return h;
}
static inline float gradd(unsigned int h, float x, float y, float z) {
    // 3 baytlık rastgele gradyan
    float gx = (float)(int)(h & 1023) * (2.0f/1023.0f) - 1.0f;
    float gy = (float)(int)((h >> 10) & 1023) * (2.0f/1023.0f) - 1.0f;
    float gz = (float)(int)((h >> 20) & 1023) * (2.0f/1023.0f) - 1.0f;
    return gx*x + gy*y + gz*z;
}
// q ekseni P hücrede bir döner; dönerken s ekseni M hücre kayar (iz bırakan sarmal kollar)
static inline float pnoise(float s, float q, float w, int P, int M, int seed) {
    float fs = floor(s), fq = floor(q), fw = floor(w);
    int is = (int)fs, iq = (int)fq, iw = (int)fw;
    float x = s - fs, y = q - fq, z = w - fw;
    int wrap0 = floor((float)iq / (float)P);
    int j0 = iq - wrap0 * P;
    int s0 = is - wrap0 * M;
    int j1 = j0 + 1, s1 = s0;
    if (j1 >= P) { j1 -= P; s1 -= M; }
    iw += seed * 71;
    float u = x*x*x*(x*(x*6-15)+10), v = y*y*y*(y*(y*6-15)+10), t = z*z*z*(z*(z*6-15)+10);
    float n000 = gradd(hash3(s0,   j0, iw  ), x,   y,   z  );
    float n100 = gradd(hash3(s0+1, j0, iw  ), x-1, y,   z  );
    float n010 = gradd(hash3(s1,   j1, iw  ), x,   y-1, z  );
    float n110 = gradd(hash3(s1+1, j1, iw  ), x-1, y-1, z  );
    float n001 = gradd(hash3(s0,   j0, iw+1), x,   y,   z-1);
    float n101 = gradd(hash3(s0+1, j0, iw+1), x-1, y,   z-1);
    float n011 = gradd(hash3(s1,   j1, iw+1), x,   y-1, z-1);
    float n111 = gradd(hash3(s1+1, j1, iw+1), x-1, y-1, z-1);
    float a0 = n000 + u*(n100-n000), a1 = n010 + u*(n110-n010);
    float b0 = n001 + u*(n101-n001), b1 = n011 + u*(n111-n011);
    float c0 = a0 + v*(a1-a0), c1 = b0 + v*(b1-b0);
    return 1.55f * (c0 + t*(c1-c0));
}
static inline float sstep(float a, float b, float x) {
    float t = clamp((x-a)/(b-a), 0.0f, 1.0f); return t*t*(3-2*t);
}

// ------------------------------------------------------------------ geodezik
struct Ray { float x, y, z, t, px, py, pz; };   // pt sabit

static inline void deriv(uniform float a, float pt, const Ray &s, Ray &d, float &rr) {
    float a2 = a*a;
    float R2 = s.x*s.x + s.y*s.y + s.z*s.z;
    float b = R2 - a2;
    float r2 = 0.5f*(b + sqrt(b*b + 4*a2*s.z*s.z));
    float r = sqrt(r2);
    float ir = 1.0f/r;
    float az2 = a2*s.z*s.z;
    float iS4 = 1.0f/(r2*r2 + az2);         // 1/(r^4+a^2 z^2)
    float f = 2*r2*r*iS4;
    float iSig = r2*iS4;                    // 1/Sigma
    float irho2 = 1.0f/(r2 + a2);
    float lx = (r*s.x + a*s.y)*irho2, ly = (r*s.y - a*s.x)*irho2, lz = s.z*ir;
    float S = -pt + lx*s.px + ly*s.py + lz*s.pz;
    float fS = f*S;
    d.x = s.px - fS*lx; d.y = s.py - fS*ly; d.z = s.pz - fS*lz;
    d.t = -pt + fS;
    float rx = r*s.x*iSig, ry = r*s.y*iSig, rz = s.z*(r2+a2)*ir*iSig;
    float A = (s.x*s.px + s.y*s.py)*irho2 - 2*r*(lx*s.px + ly*s.py)*irho2 - s.z*s.pz*ir*ir;
    float Bx = (r*s.px - a*s.py)*irho2, By = (a*s.px + r*s.py)*irho2, Bz = s.pz*ir;
    float c = f*(3*ir - 4*r2*r*iS4);        // df/dr katkısı
    float cz = -f*2*a2*s.z*iS4;
    float h = 0.5f*S*S;
    float k = h*c + fS*A;
    d.px = k*rx + fS*Bx;
    d.py = k*ry + fS*By;
    d.pz = k*rz + fS*Bz + h*cz;
    rr = r;
}
static inline void adv(const Ray &s, const Ray &d, float h, Ray &o) {
    o.x = s.x + h*d.x; o.y = s.y + h*d.y; o.z = s.z + h*d.z; o.t = s.t + h*d.t;
    o.px = s.px + h*d.px; o.py = s.py + h*d.py; o.pz = s.pz + h*d.pz;
}

// ------------------------------------------------------------------ disk
struct DiscS { float rho; float T; };

static inline float warp_z(const uniform Params &P, float X, float Y) {
    // düğüm çizgisi yarıçapla hafifçe döner: burulmuş disk
    float w = sqrt(X*X + Y*Y) + 1e-6f;
    float k = P.warp*sstep(P.warpr, P.rout*1.05f, w);
    float tw = 0.55f*log(w*0.1f);
    return k*((Y*cos(tw)) - (X*sin(tw)));
}
static inline float omega_of(uniform float a, float r) { return 1.0f/(r*sqrt(r) + a); }

static void disc_field(const uniform Params &P, float lnr, float r, float phi, float z, float h, float t,
                       float foot, DiscS &o)
{
    // Halka bantları: her bant kendi Kepler hızıyla katı döner, komşular birbirine karışır -> sarılma sorunu yok.
    uniform const float DB = 0.22f;
    float b = lnr/DB; float ib = floor(b); float fb = b - ib;
    float sb = fb*fb*(3-2*fb);
    float w1 = sin(0.5f*PI*sb), w0 = cos(0.5f*PI*sb);
    // iç boşlukta düşen gaz hızla burulur: akıntılar ince sarmal şeritlere uzar
    phi += 2.2f*max(P.rin*0.95f/r - 1.0f, 0.0f) + 0.5f*max(P.rin*1.6f/r - 1.0f, 0.0f);
    float zh = z/h;
    uniform const int KR0 = 2, P0 = 5, M0 = 5;
    float lo = 0, hi = 0, rid = 0;
    for (uniform int k = 0; k < 2; k++) {
        float cb = ib + k;
        float rb = exp(cb*DB);
        float Om = omega_of(P.a, max(rb, 1.4f));
        float wt = (k == 0) ? w0 : w1;
        float ph = phi - Om*t + 2.399963f*cb;
        ph = ph*(0.5f/PI); ph -= floor(ph);         // 0..1
        int sd = (int)cb;
        // düşük frekanslı eğme
        float wx = pnoise(3.0f*lnr + 3*ph, 3*ph, 0.35f*zh + 0.05f*Om*t, 3, 3, sd + 900);
        float kr = KR0, amp = 1.0f, bo = 1.0f, kz = 0.55f;
        uniform int PP = P0, MM = M0;
        float s0 = lnr + 0.030f*wx;      // |d(eğme)/d(lnr)| < 1 kalmalı, yoksa desen katlanır
        for (uniform int oc = 0; oc < 11; oc++) {
            float lam = r/(kr*2.2f);
            float lw = sstep(1.2f, 3.5f, lam/foot);
            if (all(lw <= 0.0f)) break;
            cif (lw > 0.0f) {
                float s = kr*2.2f*s0 + MM*ph;
                float q = PP*ph;
                float n = pnoise(s, q, kz*zh + 0.06f*bo*Om*t, PP, MM, sd + 31*oc);
                float c = wt*amp*lw;
                if (oc < 3) lo += c*n; else hi += c*n;
                rid += c*(0.42f - abs(n));
            }
            kr *= 2.3f; PP *= 2; MM *= 2; amp *= 0.757f; bo *= 1.5f; kz *= (oc < 4) ? 1.55f : 1.9f;
        }
    }
    // yoğunluk: lognormal türbülans + ipliksi sırtlar
    float n = lo + hi;
    float he = max(1.0f + 0.60f*lo + 0.25f*rid, 0.30f);          // yüzey kabarması
    float zz = zh/he;
    float vert = exp(-0.5f*zz*zz);
    float rho = vert*exp(P.contrast*(1.15f*n + 0.85f*rid) - 0.35f*P.contrast);
    // halka boşlukları (yarıçapta düzensiz)
    float g1 = 0.5f + 0.5f*sin(8.3f*lnr + 1.7f*sin(3.7f*lnr) + 0.7f*lo);
    float g2 = 0.5f + 0.5f*sin(26.0f*lnr + 2.3f*sin(6.1f*lnr) + 1.1f*lo);
    float ring = (0.05f + 0.95f*sstep(0.05f, 0.75f, g1))*(0.45f + 0.55f*g2);
    rho *= ring;
    // iki kollu sarmal şok: öne dik, arkaya yayılan
    float pa = (phi + 2.7f*lnr)*(1.0f/PI) - 0.0072f*t + 0.16f*lo;   // iki kol
    pa -= floor(pa);
    float arm = exp(-pa*5.0f) + exp(-(1-pa)*22.0f);
    rho *= 1.0f + P.arms*(2.2f*arm - 0.55f);
    float az = abs(zz);
    o.rho = max(rho, 0.0f);
    o.T = exp(P.tvar*(0.55f*lo + 1.0f*hi + 0.55f*rid) + 0.16f*P.arms*arm) * (1.05f - 0.34f*sstep(0.1f, 2.4f, az));
}

static inline float tabf(uniform const float * uniform tab, uniform int stride, uniform int off, int i, float f) {
    #pragma ignore warning(perf)
    float a = tab[i*stride+off]; 
    #pragma ignore warning(perf)
    float b = tab[(i+1)*stride+off];
    return a + f*(b-a);
}

// ------------------------------------------------------------------ gökyüzü (eşdikdörtgen, mip zinciri)
static inline float skyc(uniform const float * uniform sky, uniform int W, uniform int H, float u, float v, uniform int c) {
    float x = u*W - 0.5f, y = v*H - 0.5f;
    float fx = floor(x), fy = floor(y);
    int x0 = (int)fx, y0 = (int)fy; float ax = x-fx, ay = y-fy;
    int x1 = x0+1, y1 = min(y0+1, H-1); y0 = clamp(y0, 0, H-1);
    if (x0 < 0) x0 += W; if (x1 >= W) x1 -= W; if (x0 >= W) x0 -= W;
    #pragma ignore warning(perf)
    float a = sky[3*(y0*W+x0)+c], b = sky[3*(y0*W+x1)+c], d = sky[3*(y1*W+x0)+c], e = sky[3*(y1*W+x1)+c];
    return (a + ax*(b-a))*(1-ay) + (d + ax*(e-d))*ay;
}

export void kerr_sky(uniform const Params * uniform Pp, uniform int n, uniform const float dirx[], uniform const float diry[],
                     uniform const float dirz[], uniform const float gs[], uniform const float lod[], uniform const float trans[],
                     uniform const float * uniform * uniform mips, uniform float rgb[])
{
    uniform const Params &P = *Pp;
    foreach (i = 0 ... n) {
        float T = trans[i];
        cif (T > 0.002f && gs[i] > 0) {
            float u = atan2(diry[i], dirx[i])*(0.5f/PI); u -= floor(u);
            float v = acos(clamp(dirz[i], -1.0f, 1.0f))/PI;
            float L = clamp(lod[i], 0.0f, P.skyL-1.001f);
            int l0 = (int)L; float fl = L-l0;
            float g = gs[i];
            // geniş bantlı kaynak: parlaklık ~ g^4, renk mavi/kırmızıya kayar (aşırı değerler yumuşatılır)
            float gg = min(pow(g, 3.0f), 30.0f + 3*g);
            float sh = clamp(log(g), -1.5f, 1.8f);
            float tr = exp(-0.55f*sh), tb = exp(0.75f*sh);
            foreach_unique (ll in l0) {
                uniform int W0 = P.skyW >> ll, H0 = P.skyH >> ll, W1 = P.skyW >> (ll+1), H1 = P.skyH >> (ll+1);
                float c[3];
                for (uniform int k = 0; k < 3; k++) {
                    float a = skyc(mips[ll], W0, H0, u, v, k), b = skyc(mips[ll+1], W1, H1, u, v, k);
                    c[k] = a + fl*(b-a);
                }
                float m = T*gg*P.skygain;
                rgb[3*i+0] += m*c[0]*tr; rgb[3*i+1] += m*c[1]; rgb[3*i+2] += m*c[2]*tb;
            }
        }
    }
}

// ------------------------------------------------------------------ ana döngü
export void kerr_trace(uniform const Params * uniform Pp, uniform const float * uniform vel, uniform const float * uniform bb,
                       uniform int n, uniform const float px[], uniform const float py[], uniform const float ju[], uniform const float jn[],
                       uniform float rgb[], uniform float trans[], uniform float dx[], uniform float dy[], uniform float dz[],
                       uniform float gs[], uniform float foot_out[], uniform int nsteps[])
{
    uniform const Params &P = *Pp;
    uniform const float a = P.a, a2 = P.a*P.a;
    uniform const float zfac = 3.6f;
    foreach (i = 0 ... n) {
        float u = ju[i]; float v1 = 1-u;
        float n1, n2, n3;
        if (P.pano) {
            float lon = ((px[i]/P.W) - 0.5f)*2*PI, lat = (0.5f - py[i]/P.H)*PI;
            n1 = cos(lat)*sin(lon); n2 = sin(lat); n3 = cos(lat)*cos(lon);
        } else {
            n1 = (2*px[i]/P.W - 1)*P.tanx + P.shx; n2 = (1 - 2*py[i]/P.H)*P.tany + P.shy; n3 = 1;
            float il = rsqrt(n1*n1+n2*n2+n3*n3); n1 *= il; n2 *= il; n3 *= il;
        }
        float q[4];
        for (uniform int m = 0; m < 4; m++) {
            q[m] = -(P.tetA[m]*v1 + P.tetB[m]*u) + n1*(P.tetA[4+m]*v1 + P.tetB[4+m]*u)
                 + n2*(P.tetA[8+m]*v1 + P.tetB[8+m]*u) + n3*(P.tetA[12+m]*v1 + P.tetB[12+m]*u);
        }
        Ray s;
        s.x = P.camA[0]*v1 + P.camB[0]*u; s.y = P.camA[1]*v1 + P.camB[1]*u; s.z = P.camA[2]*v1 + P.camB[2]*u;
        s.t = P.tA*v1 + P.tB*u;
        // indeksi indir
        float R2 = s.x*s.x + s.y*s.y + s.z*s.z; float bb0 = R2 - a2;
        float r2 = 0.5f*(bb0 + sqrt(bb0*bb0 + 4*a2*s.z*s.z)); float r = sqrt(r2);
        float f = 2*r2*r/(r2*r2 + a2*s.z*s.z);
        float lx = (r*s.x + a*s.y)/(r2+a2), ly = (r*s.y - a*s.x)/(r2+a2), lz = s.z/r;
        float lq = q[0] + lx*q[1] + ly*q[2] + lz*q[3];
        float pt = -q[0] + f*lq;
        s.px = q[1] + f*lq*lx; s.py = q[2] + f*lq*ly; s.pz = q[3] + f*lq*lz;
        float q0 = sqrt(s.px*s.px + s.py*s.py + s.pz*s.pz);
        float lim = 400.0f*max(q0, abs(pt));

        float cr = 0, cg = 0, cb = 0, Tr = 1;
        float scam = 0;             // kameradan yol
        float turn = 0;             // toplam sapma (ikincil görüntüler için ayak izi büyümesi)
        float vx0 = 0, vy0 = 0, vz0 = 0;
        int fate = 0; int st = 0;
        float rnd = jn[i];
        Ray d1; float rr;
        deriv(a, pt, s, d1, rr);
        while (st < P.maxsteps) {
            float vn = sqrt(d1.x*d1.x + d1.y*d1.y + d1.z*d1.z);
            float pn = sqrt(s.px*s.px + s.py*s.py + s.pz*s.pz);
            if (pn > lim || rr < 0.32f) { fate = 2; break; }
            bool outw = (s.x*d1.x + s.y*d1.y + s.z*d1.z) > 0;
            if (rr > P.resc && outw) { fate = 1; break; }
            float e = P.eps*(1.0f + 1.4f*sstep(5.0f, 40.0f, rr));
            float dl = e*rr/max(vn, pn*0.7f);
            Ray k2, k3, k4, tmp, e1; float dum;
            adv(s, d1, 0.5f*dl, tmp); deriv(a, pt, tmp, k2, dum);
            adv(s, k2, 0.5f*dl, tmp); deriv(a, pt, tmp, k3, dum);
            adv(s, k3, dl, tmp);      deriv(a, pt, tmp, k4, dum);
            float c6 = dl*(1.0f/6.0f);
            e1.x = s.x + c6*(d1.x + 2*(k2.x+k3.x) + k4.x);
            e1.y = s.y + c6*(d1.y + 2*(k2.y+k3.y) + k4.y);
            e1.z = s.z + c6*(d1.z + 2*(k2.z+k3.z) + k4.z);
            e1.t = s.t + c6*(d1.t + 2*(k2.t+k3.t) + k4.t);
            e1.px = s.px + c6*(d1.px + 2*(k2.px+k3.px) + k4.px);
            e1.py = s.py + c6*(d1.py + 2*(k2.py+k3.py) + k4.py);
            e1.pz = s.pz + c6*(d1.pz + 2*(k2.pz+k3.pz) + k4.pz);
            Ray d4; float r1;
            deriv(a, pt, e1, d4, r1);
            float seg = sqrt((e1.x-s.x)*(e1.x-s.x) + (e1.y-s.y)*(e1.y-s.y) + (e1.z-s.z)*(e1.z-s.z));
            float vn1 = sqrt(d4.x*d4.x + d4.y*d4.y + d4.z*d4.z);
            float cosd = (d1.x*d4.x + d1.y*d4.y + d1.z*d4.z)/(vn*vn1);
            turn += acos(clamp(cosd, -1.0f, 1.0f));

            // ---- disk hacmi
            float w0 = sqrt(s.x*s.x + s.y*s.y), w1 = sqrt(e1.x*e1.x + e1.y*e1.y);
            float wmax = max(w0, w1) + 0.02f, wmin = min(w0, w1);
            float zeta0 = s.z - warp_z(P, s.x, s.y), zeta1 = e1.z - warp_z(P, e1.x, e1.y);
            float zm = zfac*P.h0*wmax + 0.06f*seg + P.warp*0.10f*seg;
            bool hit = (wmin < P.rout*1.12f) && (min(rr, r1) < P.rout*1.12f) && (max(rr,r1) > 1.05f)
                     && !((zeta0 > zm && zeta1 > zm) || (zeta0 < -zm && zeta1 < -zm)) && Tr > 0.004f;
            cif (hit) {
                float dzz = zeta1 - zeta0;
                float ta = 0, tb = 1;
                if (abs(dzz) > 1e-6f) {
                    float t0 = (-zm - zeta0)/dzz, t1 = (zm - zeta0)/dzz;
                    ta = clamp(min(t0, t1), 0.0f, 1.0f); tb = clamp(max(t0, t1), 0.0f, 1.0f);
                }
                float hh = P.h0*0.5f*(w0+w1);
                float cz = abs(dzz)/seg;
                float del = clamp(0.28f*hh/max(cz, 0.02f), 0.28f*hh, 0.75f*hh);
                del = min(del, 0.08f*hh + 0.12f*(scam + ta*seg) + 0.004f);
                del /= P.ince;
                float len = (tb-ta)*seg;
                int ns = clamp((int)ceil(len/del), 2, (int)(56*P.ince));
                float du = (tb-ta)/ns;
                float turnf = exp(min(0.9f*max(turn - 2.3f, 0.0f), 3.5f));
                for (int j = 0; j < ns; j++) {
                    if (Tr < 0.004f) break;
                    float uu = ta + (j + rnd)*du;
                    // Hermite
                    float u2 = uu*uu; float u3 = u2*uu;
                    float h00 = 2*u3-3*u2+1, h10 = u3-2*u2+uu, h01 = 3*u2-2*u3, h11 = u3-u2;
                    float X = h00*s.x + h10*dl*d1.x + h01*e1.x + h11*dl*d4.x;
                    float Y = h00*s.y + h10*dl*d1.y + h01*e1.y + h11*dl*d4.y;
                    float Z = h00*s.z + h10*dl*d1.z + h01*e1.z + h11*dl*d4.z;
                    float w = sqrt(X*X + Y*Y);
                    Z -= warp_z(P, X, Y);
                    float rd = sqrt(max(w*w - a2, 0.05f));
                    float hloc = P.h0*w*(0.55f + 0.45f*sstep(P.rin*0.9f, P.rin*2.2f, rd));
                    cif (abs(Z) < zfac*hloc*1.05f && rd < P.rout*1.1f && rd > 0.8f) {
                        float tt = s.t + uu*(e1.t - s.t);
                        float phi = atan2(Y, X);
                        float dist = scam + uu*seg;
                        float foot = max(P.pixang*dist*turnf, 1e-4f);
                        DiscS D;
                        disc_field(P, log(rd), rd, phi, Z, hloc, tt, foot, D);
                        // yüzey yoğunluğu profili
                        float edge_in = sstep(P.rin*0.80f, P.rin*1.22f, rd);
                        float edge_out = 1 - sstep(P.rout*0.55f, P.rout*1.05f, rd);
                        // iç boşluk: diskten kopup düşen seyrek akıntılar
                        float st0 = P.stream*(1-edge_in)*sstep(1.15f, 1.9f, rd)*D.rho*D.rho*0.6f;
                        float dens = edge_in*edge_out*D.rho*pow(P.rin/max(rd,P.rin), 0.55f) + st0;
                        // gaz hızı tablosu
                        float fi = clamp((rd - P.vel_r0)/P.vel_dr, 0.0f, P.nvel-1.01f);
                        int ii = (int)fi; float ff = fi - ii;
                        float ut = tabf(vel, 3, 0, ii, ff), uR = tabf(vel, 3, 1, ii, ff), uP = tabf(vel, 3, 2, ii, ff);
                        float iw = 1.0f/w;
                        float ux = uR*X*iw - uP*Y, uy = uR*Y*iw + uP*X;
                        float ppx = s.px + uu*(e1.px-s.px), ppy = s.py + uu*(e1.py-s.py);
                        float nue = pt*ut + ppx*ux + ppy*uy;
                        cif (nue > 1e-4f) {
                            float g = 1.0f/nue;
                            float ds = du*dl*nue;
                            float dtau = P.kappa*dens*ds/(P.h0*max(rd, 1.0f));
                            float al = 1 - exp(-dtau);
                            float rx = rd/P.rin;
                            float Tl = P.Tin*pow(max(rx, 0.75f), -P.tslope)*max(D.T, 0.25f);
                            float To = clamp(Tl*g*P.wb, 700.0f, 60000.0f);
                            float bi = clamp((log(To) - P.bb_l0)/P.bb_dl, 0.0f, P.nbb-1.01f);
                            int bj = (int)bi; float bf = bi - bj;
                            float I = pow(Tl/P.Tin, P.ipow);
                            float gb = pow(g, P.beta);
                            float Q = P.gain*I*gb*al*Tr;
                            cr += Q*tabf(bb, 3, 0, bj, bf); cg += Q*tabf(bb, 3, 1, bj, bf); cb += Q*tabf(bb, 3, 2, bj, bf);
                            Tr *= 1 - al;
                        }
                    }
                }
            }
            // ---- kutup jeti: ince, optikçe saydam sinkrotron pusu
            if (P.jet > 0) {
                float zz = 0.5f*(s.z+e1.z), xx = 0.5f*(s.x+e1.x), yy = 0.5f*(s.y+e1.y);
                float ww = sqrt(xx*xx + yy*yy);
                float az = abs(zz);
                cif (az > 1.2f && az < 120.0f && ww < 20.0f) {
                    float wj = 0.35f + 0.30f*pow(az, 0.66f);
                    float q1 = (ww - 0.85f*wj)/(0.30f*wj);
                    float ang = atan2(yy, xx);
                    float hel = 0.55f + 0.45f*sin(2*ang - 5.0f*log(az)*1.6f + 0.22f*s.t);      // sarmal manyetik alan izi
                    float prof = exp(-q1*q1)*(0.35f + 0.9f*hel*hel) + 0.8f*exp(-(ww*ww)/(0.10f*wj*wj));
                    float dug = 0.70f + 0.30f*sin(7.0f*log(az) - 0.16f*s.t);
                    float ax = sstep(1.2f, 4.0f, az)*exp(-az/34.0f)/(1 + 0.16f*az);
                    float mu = d1.z/vn*(zz > 0 ? 1.0f : -1.0f);     // geriye izlenen ışın yönü
                    float dop = 0.60f/(1.0f + 0.62f*mu);
                    float J = P.jet*prof*ax*dug*seg*dop*dop*Tr*(1 - exp(-0.02f*scam*scam));
                    float so = sstep(6.0f, 50.0f, az);
                    cr += (0.50f + 0.30f*so)*J; cg += (0.42f - 0.14f*so)*J; cb += 1.25f*J;
                }
            }
            scam += seg;
            s = e1; d1 = d4; rr = r1;
            st++;
        }
        if (fate == 1) {
            float vn = 1.0f/sqrt(d1.x*d1.x + d1.y*d1.y + d1.z*d1.z);
            dx[i] = d1.x*vn; dy[i] = d1.y*vn; dz[i] = d1.z*vn;
            gs[i] = pt > 1e-5f ? 1.0f/pt : -1.0f;
        } else {
            if (P.flash > 0 && fate == 2) {
                float c = n1*P.flashd[0] + n2*P.flashd[1] + n3*P.flashd[2];
                float th2 = max(2 - 2*c, 0.0f)/(P.flashw*P.flashw);
                float F = P.flash*Tr*(exp(-th2) + 0.012f/(0.05f + th2/(1 + 0.02f*th2)));
                cr += 0.42f*F; cg += 0.66f*F; cb += 1.30f*F;
            }
            dx[i] = 0; dy[i] = 0; dz[i] = 0; gs[i] = -1; Tr = 0; }
        rgb[3*i] = cr; rgb[3*i+1] = cg; rgb[3*i+2] = cb;
        trans[i] = Tr; foot_out[i] = turn; nsteps[i] = st;
    }
}
