// HANGIMIZ — iki kara deligin karsilasmasi. Her kare yalnizca t'nin fonksiyonudur.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <string>
#include <map>
#include <algorithm>
#include <fstream>
using namespace std;
typedef float f32; typedef uint32_t u32;
static const int W=1920,H=1080; static const f32 PI=3.14159265f, F=1.7f, SC=F*H*.5f;
// ---------- temel
struct V3{f32 x,y,z;};
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,f32 s){return{a.x*s,a.y*s,a.z*s};}
static inline f32 dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V3 norm(V3 a){return a*(1.f/sqrtf(dot(a,a)+1e-12f));}
static inline V3 mix(V3 a,V3 b,f32 t){return a+(b-a)*t;}
static inline f32 mixf(f32 a,f32 b,f32 t){return a+(b-a)*t;}
static inline f32 clamp01(f32 x){return x<0?0:x>1?1:x;}
static inline f32 ss(f32 a,f32 b,f32 x){x=clamp01((x-a)/(b-a));return x*x*(3-2*x);}
static inline f32 fr(f32 x){return x-floorf(x);}
static inline u32 hs(u32 x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;return x;}
static inline f32 rnd(u32 i,u32 k){return (hs(i*0x9E3779B1u+k*0x85EBCA77u+0x1234567u)>>8)*(1.f/16777216.f);}
static inline f32 gau(u32 i,u32 k){f32 u=rnd(i,k)+1e-7f,v=rnd(i,k+771);return sqrtf(-2*logf(u))*cosf(2*PI*v);}
static inline f32 h3(int x,int y,int z){return (hs((u32)x*73856093u^(u32)y*19349663u^(u32)z*83492791u)>>8)*(1.f/16777216.f);}
static f32 vn(f32 x,f32 y,f32 z){ // deger gurultusu [-1,1]
  f32 fx=floorf(x),fy=floorf(y),fz=floorf(z);int X=(int)fx,Y=(int)fy,Z=(int)fz;x-=fx;y-=fy;z-=fz;
  x=x*x*(3-2*x);y=y*y*(3-2*y);z=z*z*(3-2*z);
  #define LRP(a,b,t) ((a)+((b)-(a))*(t))
  f32 r=LRP(LRP(LRP(h3(X,Y,Z),h3(X+1,Y,Z),x),LRP(h3(X,Y+1,Z),h3(X+1,Y+1,Z),x),y),LRP(LRP(h3(X,Y,Z+1),h3(X+1,Y,Z+1),x),LRP(h3(X,Y+1,Z+1),h3(X+1,Y+1,Z+1),x),y),z);
  return r*2-1;}
static f32 fbm(f32 x,f32 y,f32 z,int o){f32 a=.5f,s=0;for(int i=0;i<o;i++){s+=a*vn(x,y,z);x=x*2.03f+17.1f;y=y*2.03f+3.7f;z=z*2.03f+9.2f;a*=.5f;}return s;}

// ---------- kara cisim rengi (dogrusal sRGB, parlaklik=1)
static V3 bbT[512];
static V3 bbraw(f32 K){f32 t=K/100,r,g,b;
  r=t<=66?255:329.698727446f*powf(t-60,-.1332047592f);
  g=t<=66?99.4708025861f*logf(t)-161.1195681661f:288.1221695283f*powf(t-60,-.0755148492f);
  b=t>=66?255:t<=19?0:138.5177312231f*logf(t-10)-305.0447927307f;
  auto L=[](f32 c){c=clamp01(c/255);return c<=.04045f?c/12.92f:powf((c+.055f)/1.055f,2.4f);};
  V3 c={L(r),L(g),L(b)};f32 Y=.2126f*c.x+.7152f*c.y+.0722f*c.z;return c*(1/Y);}
static void bbinit(){for(int i=0;i<512;i++)bbT[i]=bbraw(900*powf(30000/900.f,i/511.f));}
static inline V3 bb(f32 K){f32 x=logf(max(K,900.f)/900)/logf(30000/900.f)*511;int i=min((int)x,510);if(i<0)i=0;return mix(bbT[i],bbT[i+1],min(x-i,1.f));}

struct Buf{int w,h;vector<f32>d;void init(int a,int b){w=a;h=b;d.assign((size_t)a*b*3,0);}void clear(){fill(d.begin(),d.end(),0.f);}};
static Buf hdr;
static void blur3(Buf&b,int passes){vector<f32>t(b.d.size());
  while(passes--){
    #pragma GCC ivdep
    for(int y=0;y<b.h;y++)for(int x=0;x<b.w;x++){int a=max(x-1,0),c=min(x+1,b.w-1);for(int k=0;k<3;k++)t[(y*b.w+x)*3+k]=.25f*b.d[(y*b.w+a)*3+k]+.5f*b.d[(y*b.w+x)*3+k]+.25f*b.d[(y*b.w+c)*3+k];}
    for(int y=0;y<b.h;y++){int a=max(y-1,0),c=min(y+1,b.h-1);for(int x=0;x<b.w*3;x++)b.d[y*b.w*3+x]=.25f*t[a*b.w*3+x]+.5f*t[y*b.w*3+x]+.25f*t[c*b.w*3+x];}}}
static void upadd(Buf&lo,Buf&hi,f32 g,f32 fs=0){f32 fsx=fs>0?fs:(f32)lo.w/hi.w,fsy=fs>0?fs:(f32)lo.h/hi.h; // hi += g*bilinear(lo)
  for(int y=0;y<hi.h;y++){f32 v=(y+.5f)*fsy-.5f;int Y=(int)floorf(v);f32 fy=v-Y;int y0=max(Y,0),y1=min(Y+1,lo.h-1);
    for(int x=0;x<hi.w;x++){f32 u=(x+.5f)*fsx-.5f;int X=(int)floorf(u);f32 fx=u-X;int x0=max(X,0),x1=min(X+1,lo.w-1);
      f32*a=&lo.d[(y0*lo.w+x0)*3],*b=&lo.d[(y0*lo.w+x1)*3],*c=&lo.d[(y1*lo.w+x0)*3],*d=&lo.d[(y1*lo.w+x1)*3];f32*o=&hi.d[(y*hi.w+x)*3];
      for(int k=0;k<3;k++)o[k]+=g*((a[k]*(1-fx)+b[k]*fx)*(1-fy)+(c[k]*(1-fx)+d[k]*fx)*fy);}}}
static void down(Buf&hi,Buf&lo){for(int y=0;y<lo.h;y++)for(int x=0;x<lo.w;x++){int X=min(x*2,hi.w-2),Y=min(y*2,hi.h-2);for(int k=0;k<3;k++)lo.d[(y*lo.w+x)*3+k]=.25f*(hi.d[(Y*hi.w+X)*3+k]+hi.d[(Y*hi.w+X+1)*3+k]+hi.d[((Y+1)*hi.w+X)*3+k]+hi.d[((Y+1)*hi.w+X+1)*3+k]);}}

static V3 star(V3 d){V3 o={0,0,0};for(int L=0;L<2;L++){f32 S=L?95:48;V3 q=d*S;int X=(int)floorf(q.x),Y=(int)floorf(q.y),Z=(int)floorf(q.z);u32 h=hs((u32)X*73856093u^(u32)Y*19349663u^(u32)Z*83492791u^(L*77u));if((h&1023)>26)continue;V3 c={X+.3f+.4f*rnd(h,1),Y+.3f+.4f*rnd(h,2),Z+.3f+.4f*rnd(h,3)};V3 e=q-c;f32 b=expf(-dot(e,e)*(L?46:70))*powf(rnd(h,4),4)*2.6f;o=o+bb(2600+7000*rnd(h,5))*b;}
  f32 g=dot(d,norm({.2f,.75f,.55f}));f32 m=expf(-g*g*14)*clamp01(.45f+1.4f*fbm(d.x*3.2f,d.y*3.2f,d.z*3.2f,4));o=o+bb(3300)*(m*.016f);return o;}
struct Mask{int w=0,h=0;f32 off=0;vector<f32>a;};
static map<string,Mask> TX;
static void loadText(){ifstream f("assets/metin.txt");string n;f32 o;while(f>>n>>o){Mask m;m.off=o;FILE*q=fopen(("assets/"+n+".msk").c_str(),"rb");if(!q)exit(1);int d[2];(void)!fread(d,4,2,q);m.w=d[0];m.h=d[1];m.a.resize(m.w*m.h);(void)!fread(m.a.data(),4,m.a.size(),q);fclose(q);TX[n]=m;}}
static void put(const char*n,f32 y,V3 c,f32 a,f32 dx=0){if(a<=.003f)return;const Mask&m=TX.at(n);int x0=(int)roundf(W*.5f+m.off+dx),y0=(int)roundf(y-m.h*.5f);
  for(int j=0;j<m.h;j++)for(int i=0;i<m.w;i++){int X=x0+i,Y=y0+j;if(X<0||Y<0||X>=W||Y>=H)continue;f32 v=m.a[j*m.w+i]*a;f32*p=&hdr.d[(Y*W+X)*3];p[0]=p[0]*(1-v)+c.x*v;p[1]=p[1]*(1-v)+c.y*v;p[2]=p[2]*(1-v)+c.z*v;}}
static void shade(f32 cy,f32 sx,f32 sy,f32 a){for(int y=0;y<H;y++){f32 dy=(y-cy)/sy;f32 gy=expf(-dy*dy);if(gy*a<.004f)continue;for(int x=0;x<W;x++){f32 dx=max(0.f,fabsf(x-W*.5f)-sx)/170;f32 k=1-a*gy*expf(-dx*dx);f32*p=&hdr.d[(y*W+x)*3];p[0]*=k;p[1]*=k;p[2]*=k;}}}
static f32 pulse(double t,double a,double b,double f1=.6,double f2=.5){return ss(a,a+f1,t)*(1-ss(b-f2,b,t));}

// ========== YORUNGE ==========  audio.py ayni formulleri kullanir
static const double TC=52, T2=13.6, TAU0=TC-T2, W0=.20, A0=15.5, PW=.8, PA=.34, VOUT=4.6;
static double sep(double t){double u=max(TC-t,0.);return u<=0?0:A0*pow(u/TAU0,PA);}
static double phi(double t){double u=max(TC-t,0.);double p=W0*TAU0/(1-PW);return p*(1-pow(u/TAU0,1-PW))+.35;}
struct Sc{V3 c1,c2,n1,n2,u1,w1,u2,w2;f32 m1,m2,cap1,cap2,in1,out1,in2,out2,b1,b2,arms,post,a;double t;V3 o,r,u,f;f32 Rb;};
static void basis(V3 n,V3&u,V3&w){u=norm(cross(V3{0,0,1},n));w=cross(n,u);}
static V3 tilt(f32 th,f32 az){return{sinf(th)*cosf(az),cosf(th),sinf(th)*sinf(az)};}
static Sc state(double t){Sc s;s.t=t;s.arms=0;s.post=0;s.b1=s.b2=1;s.m1=s.m2=1;s.cap1=s.cap2=1.04f;s.in1=s.in2=2.9f;s.out1=s.out2=7.4f;V3 cam,tgt={0,0,0};f32 roll=0;
  if(t<T2){ // 1: yalniz; ardindaki isik halkaya donusur (Einstein halkasi)
    f32 u=(f32)(t/T2);s.a=26;s.c1={0,0,0};s.n1=tilt(.10f,1.2f);s.n2=tilt(1.15f,1.75f);s.in2=2.2f;s.out2=7.f;f32 D=mixf(23,16.8f,ss(-.1f,1.f,u));
    f32 off=mixf(-27.f,.25f,ss(.33f,.87f,u));cam={0,1.35f,-D};s.c2=norm(s.c1-cam)*26.f+V3{off*.55f,-off*.10f,0};
    s.b1=ss(1.6f,4.2f,t);s.b2=ss(8.5f,10.6f,t)*3.0f;tgt={0,mixf(-.5f,-1.75f,ss(.1f,.9f,u)),0};roll=-.12f+.05f*u;}
  else{f32 a=(f32)sep(t);double p=phi(t);s.a=a;V3 d={(f32)cos(p),0,(f32)sin(p)};s.c1=d*(-.5f*a);s.c2=d*(.5f*a);f32 al=ss(24.f,3.f,(f32)(TC-t));s.n1=tilt(.26f*(1-al),.6f);s.n2=tilt(.34f*(1-al),3.6f);
    f32 in=max(1.55f,min(2.9f,.42f*a)),out=min(7.4f,.46f*a+.5f);s.in1=s.in2=in;s.out1=s.out2=max(out,in+.7f);f32 hot=1+2.2f*powf(clamp01(1-(f32)(TC-t)/3.f),2);s.b1=s.b2=hot;
    f32 mg=ss(2.7f,1.1f,a);s.cap1=s.cap2=1.04f+.86f*mg;s.in1=s.in2=mixf(in,max(in,s.cap1+.16f),mg);s.out1=s.out2=max(s.out1,s.in1+.75f);s.arms=1;
    if(t>=TC){f32 q=(f32)(t-TC);s.b1=s.b2=0;s.m1=s.m2=.95f;f32 dl=.62f*expf(-q/.42f);f32 an=(f32)(p+q*15);V3 e={cosf(an),0,sinf(an)};s.c1=e*(-dl);s.c2=e*dl;s.cap1=s.cap2=1.93f;s.post=ss(.6f,6.5f,q);}
    if(t<30.6){f32 u=(f32)((t-T2)/(30.6-T2));f32 az=-.15f+.32f*u,el=.13f+.10f*u,D=mixf(29,23.5f,u);cam={D*sinf(az)*cosf(el),D*sinf(el),-D*cosf(az)*cosf(el)};tgt={0,-1.2f,0};roll=.05f-.07f*u;}
    else if(t<37){f32 u=(f32)((t-30.6)/6.4);f32 az=.9f+.18f*u,el=.52f+.10f*u,D=mixf(27,23,u);cam={D*sinf(az)*cosf(el),D*sinf(el),-D*cosf(az)*cosf(el)};tgt={0,-1.6f,0};roll=-.08f;}
    else if(t<46.4){ // omuz ustu: kamera yorungeyle doner
      f32 u=(f32)((t-37)/9.4);double pc=phi(t)*.985+.0;V3 e={(f32)cos(pc-.50+.24*u),0,(f32)sin(pc-.50+.24*u)};cam=e*(-(a*.5f+12.4f-1.6f*u))+V3{0,3.3f+.9f*u,0};tgt=d*(a*.05f)+V3{0,-2.5f,0};roll=.10f-.10f*u;}
    else{f32 u=(f32)((t-46.4)/5.6);f32 el,D,az;if(t<TC){el=.98f+.10f*u;D=mixf(27,21.5f,u*u*(3-2*u));az=2.1f+.16f*u;}
      else{f32 q=(f32)(t-TC);el=mixf(1.08f,.17f,ss(1.5f,11.5f,q));D=21.5f+1.6f*q*expf(-q*.5f);D=mixf(D,19.f,ss(2,9,q));f32 pb=clamp01((q-10.2f)/16.5f);D*=expf(3.15f*pb*pb*(3-2*pb));az=2.26f+.030f*q;}
      cam={D*sinf(az)*cosf(el),D*sinf(el),-D*cosf(az)*cosf(el)};roll=t<TC?0.f:-.16f*ss(2,11,(f32)(t-TC));f32 lk=t<TC?0.f:ss(4,11,(f32)(t-TC));tgt={0,-.8f*lk*(D<40?1.f:D/40),0};}}
  basis(s.n1,s.u1,s.w1);basis(s.n2,s.u2,s.w2);s.o=cam;s.f=norm(tgt-cam);V3 r=norm(cross(V3{0,1,0},s.f)),up=cross(s.f,r);s.r=r*cosf(roll)+up*sinf(roll);s.u=up*cosf(roll)-r*sinf(roll);s.Rb=max(s.a*.5f+17.f,20.f);if(t<T2)s.Rb=24;return s;}

// ========== GAZ ==========
static const V3 BL={.30f,.88f,2.55f};static const V3 BD={.22f,.76f,2.9f};
static void diskS(V3 q,V3 dir,V3 n,V3 u,V3 w,f32 in,f32 out,f32 T0,f32 br,f32 tm,f32 seed,V3&c,f32&al){al=0;c={0,0,0};f32 x=dot(q,u),z=dot(q,w);f32 r=sqrtf(x*x+z*z);if(r<in||r>out)return;f32 an=atan2f(z,x);
  f32 om=1.15f/powf(r,1.5f);f32 a=an-om*tm*1.5f;f32 lr=logf(r)*9+seed;f32 ca=cosf(a),sa=sinf(a);f32 nn=fbm(lr*1.25f,ca*2.3f+7,sa*2.3f,4)*1.25f+.55f*fbm(lr*4.2f,ca*4.6f,sa*4.6f+3,3);f32 den=clamp01(.46f+1.05f*nn);den*=den;
  f32 e=ss(in,in+.35f,r)*(1-ss(in+(out-in)*.35f,out,r));f32 v=sqrtf(.5f/max(r-1,.55f));V3 vel=(u*(-sinf(an))+w*cosf(an))*v;f32 g=sqrtf(max(1-v*v,.05f))/(1+dot(vel,dir))*sqrtf(max(1-1/r,.05f))*1.25f;
  f32 I=4.4f*powf(2.9f/r,2.2f)*powf(g,2.4f)*br;V3 hue=T0>6000?mix(BD,V3{.62f,1.f,2.1f},clamp01((g-.55f)*.9f+.9f*(2.9f/r-.45f))):bb(max(T0*powf(2.9f/r,.72f)*mixf(1,g,.7f),1000.f));c=hue*(I*(.10f+1.25f*den)*e);al=clamp01(e*(.35f+.75f*den));}
static void armS(f32 x,f32 z,const Sc&s,V3&c,f32&al){al=0;c={0,0,0};f32 r=sqrtf(x*x+z*z);f32 a=s.a;if(s.t<T2)return;f32 an=atan2f(z,x);V3 o={0,0,0};f32 tot=0;
  if(r>a*.36f&&r<46){double te=s.t-max(0.f,r-.5f*a)/VOUT;f32 te_=(f32)(TC-te);f32 amp=ss(24.f,7.f,te_)*(te<TC?1.f:0.f)*ss(a*.36f,a*.56f+.3f,r);
    if(s.t>TC)amp*=ss(0,.35f,te_);
    {f32 d1=hypotf(x-s.c1.x,z-s.c1.z),d2=hypotf(x-s.c2.x,z-s.c2.z);f32 k0=s.t<TC?s.in1:2.6f;amp*=ss(k0*.95f,k0*1.7f,d1)*ss(k0*.95f,k0*1.7f,d2);}
    if(amp>.002f){f32 pe=(f32)fmod(phi(te),2*M_PI);f32 fl=powf(3.4f/max(r,3.4f),.95f)*amp*(1+1.8f*powf(clamp01(1-te_/2.5f),2));f32 tw=te_>0?powf(max(te_,.02f),.25f):.4f;
      f32 n1=fbm((f32)te*1.7f*(1+.4f/tw),cosf(an)*3.1f,sinf(an)*3.1f,4),n2=fbm((f32)te*5.3f,cosf(an)*8.5f,sinf(an)*8.5f+5,3);f32 nn=clamp01(.42f+1.15f*n1+.6f*n2);
      for(int k=0;k<2;k++){f32 d=remainderf(an-pe-(k?0.f:PI),2*PI);d+=.30f*n1;f32 g=expf(-powf(d/(d>0?.34f:.72f),2));f32 q=g*(.06f+1.2f*nn*nn)*fl;o=o+(k?BD:bb(1900))*(q*(k?1.0f:1.15f));tot+=q;}}}
  if(s.post>0){f32 in=5.05f,out=14.5f;if(r>in&&r<out){f32 tm=(f32)(s.t-TC);f32 om=2.4f/powf(r,1.5f);f32 A=an-om*tm*1.25f;f32 ca=cosf(A),sa=sinf(A);f32 lr=logf(r)*9;f32 nn=fbm(lr*1.2f,ca*2.3f+7,sa*2.3f,4)*1.25f+.55f*fbm(lr*4.2f,ca*4.6f,sa*4.6f+3,3);f32 den=clamp01(.46f+1.05f*nn);den*=den;
      f32 e=ss(in,in+.6f,r)*(1-ss(in+3.0f,out,r));f32 v=sqrtf(.95f/max(r-1.9f,.8f));V3 vel={-sinf(an)*v,0,cosf(an)*v};V3 dir=norm(V3{x,0,z}-s.o);f32 g=sqrtf(max(1-v*v,.05f))/(1+dot(vel,dir))*sqrtf(1-1.9f/r)*1.25f;
      f32 mx=.5f+.5f*sinf(A*2+logf(r)*5.5f+2.2f*fbm(ca*1.7f,sa*1.7f,lr*.3f,3));mx=ss(.15f,.85f,mx);f32 cv=.42f*ss(6,20,tm);V3 k=mix(bb(2300),BL,mx);k=mix(k,bb(5200),cv);f32 I=3.3f*powf(in/r,2.1f)*powf(g,2.2f)*(.10f+1.25f*den)*e*s.post;o=o+k*I;tot+=e*(.35f+.75f*den)*s.post;}}
  c=o;al=clamp01(tot*.8f);}

// ========== ISIN ==========
static const int B=16;
static void batch(const Sc&s,int y,int x0,f32 fx,f32 fy,f32*out){
      alignas(64) f32 px[B],py[B],pz[B],vx[B],vy[B],vz[B],ha[B],hb[B],ox[B],oy[B],oz[B],ra[B],rb[B],q1[B],q2[B],o1[B],o2[B];int al[B];f32 cr[B]={0},cg[B]={0},cb[B]={0},tr[B];int alive=0;
      auto addc=[&](int k,V3 c,f32 a){cr[k]+=tr[k]*c.x;cg[k]+=tr[k]*c.y;cb[k]+=tr[k]*c.z;tr[k]*=1-a;};
      for(int k=0;k<B;k++){f32 X=(x0+k+fx-W*.5f)/SC,Y=-(y+fy-H*.5f)/SC;V3 d=norm(s.f+s.r*X+s.u*Y);V3 p=s.o;tr[k]=1;al[k]=1;
        f32 b=dot(p,d),cc=dot(p,p)-s.Rb*s.Rb;f32 t0=0;if(cc>0){f32 D=b*b-cc;if(D>0&&-b-sqrtf(D)>0)t0=-b-sqrtf(D);else{al[k]=0;t0=1e9;}}
        if(s.t>=T2&&fabsf(d.y)>1e-5f){f32 h=-p.y/d.y;if(h>0&&h<t0&&(al[k]==0||h<t0)){V3 c;f32 a;armS(p.x+d.x*h,p.z+d.z*h,s,c,a);addc(k,c,a);}}
        if(al[k])p=p+d*t0;px[k]=p.x;py[k]=p.y;pz[k]=p.z;vx[k]=d.x;vy[k]=d.y;vz[k]=d.z;V3 A=cross(p-s.c1,d),C=cross(p-s.c2,d);ha[k]=dot(A,A)*s.m1;hb[k]=dot(C,C)*s.m2;o1[k]=dot(p-s.c1,s.n1);o2[k]=dot(p-s.c2,s.n2);alive|=al[k];}
      const f32 R2=s.Rb*s.Rb*1.02f,Rin=s.Rb*.5f,Riv=1/(s.Rb*.5f);const bool late=s.t>TC-.3&&s.t<TC;const f32 stp=late?.6f:1.f;const V3 c1=s.c1,c2=s.c2,n1=s.n1,n2=s.n2;const f32 ka=s.cap1*s.cap1,kb=s.cap2*s.cap2;const bool gas=s.t>=T2;const f32 sbr=mixf(.85f,.30f,ss(63.f,71.f,(f32)s.t));
      for(int st=0;alive&&st<(late?380:260);st++){alive=0;
        #pragma omp simd reduction(|:alive)
        for(int k=0;k<B;k++){f32 X=px[k],Y=py[k],Z=pz[k];ox[k]=X;oy[k]=Y;oz[k]=Z;f32 ax=X-c1.x,ay=Y-c1.y,az=Z-c1.z,bx=X-c2.x,by=Y-c2.y,bz=Z-c2.z;f32 A=ax*ax+ay*ay+az*az+1e-3f,C=bx*bx+by*by+bz*bz+1e-3f;f32 rA=sqrtf(A),rC=sqrtf(C);f32 rm=rA<rC?rA:rC;
          f32 dt=.055f*rm+(rm>3?.06f*(rm-3):0.f);dt=al[k]?dt*stp:0.f;
          // acisal momentum her delige gore yeniden hesaplanir (iki merkez: korunmaz)
          f32 hx=ay*vz[k]-az*vy[k],hy=az*vx[k]-ax*vz[k],hz=ax*vy[k]-ay*vx[k];f32 h1=(hx*hx+hy*hy+hz*hz)*s.m1;hx=by*vz[k]-bz*vy[k];hy=bz*vx[k]-bx*vz[k];hz=bx*vy[k]-by*vx[k];f32 h2=(hx*hx+hy*hy+hz*hz)*s.m2;
          f32 g1=-1.5f*h1/(A*A*rA),g2=-1.5f*h2/(C*C*rC);f32 ew=(sqrtf(X*X+Y*Y+Z*Z)-Rin)*Riv;ew=ew<0?0:ew>1?1:ew;ew=1-ew*ew*(3-2*ew);g1*=ew;g2*=ew;f32 fxx=ax*g1+bx*g2,fyy=ay*g1+by*g2,fzz=az*g1+bz*g2;
          f32 mx=X+vx[k]*dt*.5f,my=Y+vy[k]*dt*.5f,mz=Z+vz[k]*dt*.5f;f32 ux=vx[k]+fxx*dt*.5f,uy=vy[k]+fyy*dt*.5f,uz=vz[k]+fzz*dt*.5f;
          ax=mx-c1.x;ay=my-c1.y;az=mz-c1.z;bx=mx-c2.x;by=my-c2.y;bz=mz-c2.z;A=ax*ax+ay*ay+az*az+1e-3f;C=bx*bx+by*by+bz*bz+1e-3f;rA=sqrtf(A);rC=sqrtf(C);g1=-1.5f*h1/(A*A*rA)*ew;g2=-1.5f*h2/(C*C*rC)*ew;
          px[k]=X+ux*dt;py[k]=Y+uy*dt;pz[k]=Z+uz*dt;vx[k]+=(ax*g1+bx*g2)*dt;vy[k]+=(ay*g1+by*g2)*dt;vz[k]+=(az*g1+bz*g2)*dt;
          ax=px[k]-c1.x;ay=py[k]-c1.y;az=pz[k]-c1.z;bx=px[k]-c2.x;by=py[k]-c2.y;bz=pz[k]-c2.z;ra[k]=ax*ax+ay*ay+az*az;rb[k]=bx*bx+by*by+bz*bz;q1[k]=ax*n1.x+ay*n1.y+az*n1.z;q2[k]=bx*n2.x+by*n2.y+bz*n2.z;alive|=al[k];}
        for(int k=0;k<B;k++)if(al[k]){const bool eaten=ra[k]<ka||rb[k]<kb;if(eaten&&!late){al[k]=0;tr[k]=0;continue;}
          bool x1=o1[k]*q1[k]<0&&ra[k]<90&&s.b1>0,x2=o2[k]*q2[k]<0&&rb[k]<90&&s.b2>0,x3=gas&&oy[k]*py[k]<0;
          if(x1|x2|x3){V3 P0={ox[k],oy[k],oz[k]},P1={px[k],py[k],pz[k]},dv=norm({vx[k],vy[k],vz[k]});V3 c;f32 a;
            f32 f1=x1?o1[k]/(o1[k]-q1[k]):2,f2=x2?o2[k]/(o2[k]-q2[k]):2;
            auto clip=[&](V3 P,V3 o,f32 cap){if(late){V3 e=P-o;f32 w=ss(cap,cap*1.16f,sqrtf(dot(e,e)));c=c*w;a*=w;}};
            for(int pass=0;pass<2;pass++){bool first=(f1<=f2)==(pass==0);if(first&&x1){diskS(mix(P0,P1,f1)-c1,dv,n1,s.u1,s.w1,s.in1,s.out1,3300,s.b1,(f32)s.t,0,c,a);clip(mix(P0,P1,f1),c2,s.cap2);addc(k,c,a);}else if(!first&&x2){diskS(mix(P0,P1,f2)-c2,dv,n2,s.u2,s.w2,s.in2,s.out2,15000,s.b2,(f32)s.t,31,c,a);clip(mix(P0,P1,f2),c1,s.cap1);addc(k,c,a);}}
            if(x3){f32 q=oy[k]/(oy[k]-py[k]);V3 h=mix(P0,P1,q);armS(h.x,h.z,s,c,a);addc(k,c,a);}
            if(tr[k]<.01f){al[k]=0;tr[k]=0;}}
          if(eaten){al[k]=0;tr[k]=0;continue;}
          o1[k]=q1[k];o2[k]=q2[k];
          f32 R=px[k]*px[k]+py[k]*py[k]+pz[k]*pz[k];if(R>R2&&px[k]*vx[k]+py[k]*vy[k]+pz[k]*vz[k]>0){al[k]=0;
            if(!gas){ // ilk sahne: ikinci kaynak kurenin disinda, duz isinla kesistir
              V3 dv=norm({vx[k],vy[k],vz[k]});V3 P={px[k],py[k],pz[k]};f32 dn=dot(dv,n2);if(fabsf(dn)>1e-4f&&s.b2>0){f32 h=-dot(P-c2,n2)/dn;if(h>0){V3 c;f32 a;diskS(P+dv*h-c2,dv,n2,s.u2,s.w2,s.in2,s.out2,15000,s.b2,(f32)s.t,31,c,a);addc(k,c,a);}}}
            else if(fabsf(vy[k])>1e-5f){f32 h=-py[k]/vy[k];if(h>0){V3 c;f32 a;armS(px[k]+vx[k]*h,pz[k]+vz[k]*h,s,c,a);addc(k,c,a);}}}}}
      for(int k=0;k<B;k++){if(tr[k]>.01f){V3 z=star(norm({vx[k],vy[k],vz[k]}));f32 sb=sbr*tr[k];cr[k]+=z.x*sb;cg[k]+=z.y*sb;cb[k]+=z.z*sb;}auto lim=[](f32 v){return v/(1+v*.035f);};out[k*3]=lim(cr[k]);out[k*3+1]=lim(cg[k]);out[k*3+2]=lim(cb[k]);}}
static void trace(double t,double sh,f32 gain){static const f32 OX[4]={.5f,.375f,.875f,.125f},OY[4]={.5f,.125f,.375f,.875f};Sc S[4];for(int k=0;k<4;k++)S[k]=state(min(t+sh*(k==0?.5:(k==1?.1:k==2?.5:.9)),(t<TC?TC-1e-5:1e9)));if(t<T2)for(auto&q:S)if(q.t>=T2)q=S[1];
  if(t>TC-.3&&t<TC){const int N=16;static f32 q[B*3];for(int j=0;j<N;j++){Sc Q=state(min(t+sh*(j+.5)/N,TC-1e-5));f32 ox=(j+.5f)/N,oy=((j*7)%N+.5f)/N;
    for(int y=0;y<H;y++)for(int x=0;x<W;x+=B){batch(Q,y,x,ox,oy,q);f32*o=&hdr.d[(y*W+x)*3];for(int k=0;k<B*3;k++)o[k]+=q[k]*gain/N;}}return;}
  static vector<f32> A(W*H*3),L(W*H);for(int y=0;y<H;y++)for(int x=0;x<W;x+=B)batch(S[0],y,x,OX[0],OY[0],&A[(y*W+x)*3]);
  for(int i=0;i<W*H;i++)L[i]=logf(1+14*(.3f*A[i*3]+.6f*A[i*3+1]+.1f*A[i*3+2]));
  for(int y=0;y<H;y++)for(int x=0;x<W;x+=B){f32 m=0;for(int k=0;k<B;k++){int i=y*W+x+k;f32 c=L[i];if(x+k>0)m=max(m,fabsf(c-L[i-1]));if(x+k<W-1)m=max(m,fabsf(c-L[i+1]));if(y>0)m=max(m,fabsf(c-L[i-W]));if(y<H-1)m=max(m,fabsf(c-L[i+W]));}
    f32*o=&hdr.d[(y*W+x)*3];const f32*p=&A[(y*W+x)*3];if(m<.085f){for(int k=0;k<B*3;k++)o[k]+=p[k]*gain;continue;}
    f32 q[3][B*3];for(int j=0;j<3;j++)batch(S[j+1],y,x,OX[j+1],OY[j+1],q[j]);for(int k=0;k<B*3;k++)o[k]+=(p[k]+q[0][k]+q[1][k]+q[2][k])*.25f*gain;}}

// ========== KARE ==========
static f32 GL[8193];static u32 FRN;static vector<unsigned char> outb;static f32 FPS=60;
static f32 aces(f32 x){x*=.72f;return clamp01((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));}
static void frame(double t){hdr.clear();const V3 am={1.0f,.60f,.24f},bl={.46f,.70f,1.0f},wh={1.0f,.95f,.90f};const f32 Y=905;const double tEnd=79.7;f32 q=(f32)(t-TC);
  if(t<tEnd){f32 g=.60f*ss(.3f,2.2f,t);if(t>=T2&&t<TC)g=.50f;if(t>=37&&t<46.4)g=.36f;if(q>=0)g=.50f*(1+1.5f*expf(-q/.35f));trace(t,.5/FPS,g);
    f32 fl=ss(77.6f,78.3f,t);if(fl>0){ // baska biri
      f32 X=1345,Yy=318;V3 gc={.36f,1.0f,.58f};fl*=1+.9f*expf(-powf((float)(t-78.3)/.28f,2));for(int y=(int)Yy-40;y<Yy+40;y++)for(int x=(int)X-40;x<X+40;x++){f32 dx=x+.5f-X,dy=y+.5f-Yy;f32 d=sqrtf(dx*dx+dy*dy);f32 bx=dx*.98f-dy*.2f,by=dy*.98f+dx*.2f;f32 v=fl*(4.2f*expf(-powf((d-7.2f)/1.25f,2))+5.f*expf(-powf(by/1.0f,2)-powf(bx/12.f,2))+.22f*expf(-d*d/190));f32*p=&hdr.d[(y*W+x)*3];p[0]+=gc.x*v;p[1]+=gc.y*v;p[2]+=gc.z*v;}}}
  // birlesme dalgasi: goruntunun kendisi dalgalanir
  if(q>0&&q<4.2f){static vector<f32> src;src=hdr.d;f32 A=34*expf(-q/1.05f)*ss(0,.05f,q);for(int y=0;y<H;y++)for(int x=0;x<W;x++){f32 dx=x-W*.5f,dy=y-H*.5f;f32 r=sqrtf(dx*dx+dy*dy)+1e-3f;f32 fr0=q*620;f32 w=expf(-powf((r-fr0)/230,2))+.45f*expf(-powf((r-fr0+420)/200,2));f32 d=A*w*sinf((r-fr0)*.030f);f32 X=x-dx/r*d,Yy=y-dy/r*d;X=max(0.f,min(W-1.01f,X));Yy=max(0.f,min(H-1.01f,Yy));int a=(int)X,b=(int)Yy;f32 fx=X-a,fy=Yy-b;const f32*p=&src[(b*W+a)*3];f32*o=&hdr.d[(y*W+x)*3];f32 br=1+.55f*w*sinf((r-fr0)*.030f)*A/34;for(int k=0;k<3;k++)o[k]=br*((p[k]*(1-fx)+p[k+3]*fx)*(1-fy)+(p[k+W*3]*(1-fx)+p[k+W*3+3]*fx)*fy);}}
  // isilti
  {static vector<Buf> D;if(D.empty()){D.resize(7);int w=W,h=H;for(auto&b:D){w=(w+1)/2;h=(h+1)/2;b.init(w,h);}}down(hdr,D[0]);for(int i=1;i<7;i++)down(D[i-1],D[i]);for(int i=6;i>=0;i--)blur3(D[i],i>4?3:2);static const f32 wt[7]={.20f,.20f,.18f,.15f,.12f,.09f,.06f};for(auto&v:D[6].d)v*=wt[6];for(int i=5;i>=0;i--){for(auto&v:D[i].d)v*=wt[i];upadd(D[i+1],D[i],1);}upadd(D[0],hdr,.30f);}
  // metin
  auto line=[&](const char*n,double a,double b,V3 c){f32 k=pulse(t,a,b);if(k>0){shade(Y,TX.at(n).w*.5f,70,.80f*k);put(n,Y,c*1.12f,k);}};
  line("t0_0",4.2,8.5,am);line("t1_0",10.9,13.6,bl);line("t2_0",14.6,17.3,am);line("t3_0",18.0,21.8,bl);line("t4_0",22.7,25.5,am);line("t5_0",26.2,30.3,bl);line("t6_0",31.5,33.9,am);line("t7_0",34.3,36.7,bl);
  {f32 e=1-ss(41.3f,41.8f,t);f32 k=ss(37.6f,38.1f,t)*e;if(k>0){shade(Y,400,70,.80f*k);put("t8_0",Y,am*1.12f,k);put("t8_1",Y,bl*1.12f,ss(39.0f,39.4f,t)*e);}}
  {f32 e=1-ss(45.8f,46.3f,t);const double s0[4]={42.2,42.85,43.4,43.85};const char*n[4]={"t9_0","t9_1","t9_2","t9_3"};f32 k=ss(42.2f,42.6f,t)*e;if(k>0){shade(Y,440,70,.80f*k);for(int i=0;i<4;i++){f32 w=ss(44.2f,45.6f,t);put(n[i],Y,mix(i&1?bl:am,wh,w*.75f)*1.12f,ss(s0[i],s0[i]+.22,t)*e);}}}
  if(t>47.0&&t<TC+.9){f32 k=ss(47.0f,47.4f,t);if(t<TC){double hp=phi(t)/M_PI;f32 f=(f32)(hp-floor(hp));bool od=((long)floor(hp))&1;f32 sp=(f32)(W0*pow((TC-t)/TAU0,-PW));f32 bw=min(.5f,.030f*sp+.06f);f32 m=f<bw?.5f+.5f*f/bw:f>1-bw?.5f+.5f*(1-f)/bw:1.f;f32 mg=ss(.35f,.02f,(f32)(TC-t));shade(Y,60,70,.75f*k);V3 ca=mix(am,wh,mg),cb=mix(bl,wh,mg);f32 a1=od?m:1-m,a2=1-a1;a1=mixf(a1,1,mg);a2=mixf(a2,1,mg);put("ben_0",Y,ca*1.15f,k*a1);put("sen_0",Y,cb*1.15f,k*a2*(a1>.99f?1.f:1.f));}
    else{f32 o=1-ss(.1f,.9f,q);shade(Y,60,70,.6f*o);put("ben_0",Y,wh*1.2f,o);put("sen_0",Y,wh*1.2f,o*.9f);}}
  line("t10_0",57.4,61.6,wh);line("t0_0",69.6,73.9,wh);
  f32 vig=.42f;for(int y=0;y<H;y++)for(int x=0;x<W;x++){f32 nx=(x+.5f)/W*2-1,ny=(y+.5f)/H*2-1;f32 r2=nx*nx*.72f+ny*ny*.42f;f32*p=&hdr.d[(y*W+x)*3];f32 v=1-vig*ss(.25f,1.3f,r2);u32 h=hs((u32)(y*W+x)*2654435761u^FRN*7919u);f32 g=((h&0xffff)+(h>>16))*(1.f/65535.f)-1;
    f32 X=p[0]*v,Y1=p[1]*v,Z=p[2]*v;f32 lm=.3f*X+.6f*Y1+.1f*Z;f32 ds=.05f+.24f*lm/(lm+2.2f);f32 o[3]={aces(mixf(X,lm,ds)),aces(mixf(Y1,lm,ds)),aces(mixf(Z,lm,ds))};f32 lum=o[0]*.3f+o[1]*.6f+o[2]*.1f;f32 ga=.008f+.026f*sqrtf(lum)*(1-lum*.7f);if(t>=tEnd)ga=0;
    for(int k=0;k<3;k++)outb[(y*W+x)*3+k]=(unsigned char)max(0.f,min(255.f,GL[(int)(sqrtf(o[k])*8192.f)]+g*255*ga*.55f+.5f));}}
int main(int c,char**v){bbinit();for(int i=0;i<=8192;i++){f32 q=i/8192.f,s=q*q;GL[i]=255*(s<=.0031308f?s*12.92f:1.055f*powf(s,1/2.4f)-.055f);}hdr.init(W,H);outb.resize(W*H*3);loadText();
  if(!strcmp(v[1],"still")){for(int i=2;i<c;i++){double t=atof(v[i]);FRN=(u32)(t*60);frame(t);char n[64];snprintf(n,64,"out/f_%07.3f.ppm",t);FILE*f=fopen(n,"wb");fprintf(f,"P6 %d %d 255\n",W,H);fwrite(outb.data(),1,outb.size(),f);fclose(f);}return 0;}
  FPS=atof(v[1]);int a=atoi(v[2]),b=atoi(v[3]);for(int i=a;i<b;i++){FRN=i;frame(i/(double)FPS);fwrite(outb.data(),1,outb.size(),stdout);}}
