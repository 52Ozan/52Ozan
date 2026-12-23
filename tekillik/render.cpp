// TEKILLIK — yazilim renderer. Her kare yalnizca t'nin fonksiyonudur.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <string>
#include <algorithm>
#include <fstream>
#include <sstream>
using namespace std;
typedef float f32; typedef uint32_t u32;
static const int W=1920,H=1080; static const f32 PI=3.14159265f, F=1.7f, SC=F*H*.5f;
static const double TP=8.0, TS=44.0, SUM=36.0, Q=2.0/3.0;
static const int N=1500000;
static f32 FPS=30;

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

// ---------- cizim hedefleri: bulaniklik yaricapina gore cozunurluk seviyeleri
struct Buf{int w,h;vector<f32>d;void init(int a,int b){w=a;h=b;d.assign((size_t)a*b*3,0);}void clear(){fill(d.begin(),d.end(),0.f);}};
static const int NL=6; static Buf L[NL]; static Buf hdr;
static inline void splat(f32 x,f32 y,f32 rad,V3 c){ // rad: piksel
  int l=0; f32 e=1; if(rad>1.1f){l=min(NL-1,(int)(log2f(rad)+.35f));}
  Buf&B=L[l];f32 s=1.f/(1<<l);e=s*s;x=x*s-.5f;y=y*s-.5f;int X=(int)floorf(x),Y=(int)floorf(y);
  if(X<0||Y<0||X>=B.w-1||Y>=B.h-1)return;f32 fx=x-X,fy=y-Y;f32*p=&B.d[(size_t)(Y*B.w+X)*3];f32*q=p+B.w*3;
  f32 a=(1-fx)*(1-fy)*e,b=fx*(1-fy)*e,cc=(1-fx)*fy*e,d=fx*fy*e;
  p[0]+=c.x*a;p[1]+=c.y*a;p[2]+=c.z*a;p[3]+=c.x*b;p[4]+=c.y*b;p[5]+=c.z*b;
  q[0]+=c.x*cc;q[1]+=c.y*cc;q[2]+=c.z*cc;q[3]+=c.x*d;q[4]+=c.y*d;q[5]+=c.z*d;}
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

// ---------- varliklar
struct Mask{int w=0,h=0;vector<f32>a;};
static Mask ldm(string n){Mask m;FILE*f=fopen(("assets/"+n+".msk").c_str(),"rb");if(!f){fprintf(stderr,"yok %s\n",n.c_str());exit(1);}int q[2];(void)!fread(q,4,2,f);m.w=q[0];m.h=q[1];m.a.resize(m.w*m.h);(void)!fread(m.a.data(),4,m.a.size(),f);fclose(f);return m;}
static vector<f32> ldb(string n){FILE*f=fopen(("assets/"+n+".bin").c_str(),"rb");if(!f){fprintf(stderr,"yok %s\n",n.c_str());exit(1);}fseek(f,0,2);long s=ftell(f);rewind(f);vector<f32>v(s/4);(void)!fread(v.data(),4,v.size(),f);fclose(f);return v;}
struct Atlas{Mask m;int cw;f32 adv;vector<int>ch;};
static Atlas lda(string n){Atlas a;a.m=ldm(n);ifstream f("assets/"+n+".txt");int c;f>>c>>a.cw>>a.adv;a.ch.resize(c);for(auto&x:a.ch)f>>x;return a;}
static vector<int> u8(const string&s){vector<int>o;for(size_t i=0;i<s.size();){unsigned char c=s[i];int n=c<128?1:c<224?2:c<240?3:4;int cp=n==1?c:c&(0xff>>(n+1));for(int k=1;k<n;k++)cp=cp<<6|(s[i+k]&63);o.push_back(cp);i+=n;}return o;}
struct Key{double t;string s;};
static vector<Key> ldk(string n){vector<Key>v;ifstream f("assets/"+n+".txt");string l;while(getline(f,l)){auto p=l.find('\t');v.push_back({atof(l.c_str()),l.substr(p+1)});}return v;}
static vector<Mask> SM,EM;static Mask HM;static Atlas AP,AC;static vector<Key>K1,K2;
static vector<f32> tabl,page,words,prom,land,city;static const int NW=62;

static void blit(const Mask&m,int sx0,int sw,f32 X,f32 Y,V3 c,f32 a){int x0=(int)roundf(X),y0=(int)roundf(Y);
  for(int y=0;y<m.h;y++){int yy=y0+y;if(yy<0||yy>=H)continue;for(int x=0;x<sw;x++){int xx=x0+x;if(xx<0||xx>=W)continue;f32 v=m.a[y*m.w+sx0+x]*a;if(v<=0)continue;f32*p=&hdr.d[(yy*W+xx)*3];p[0]=p[0]*(1-v)+c.x*v;p[1]=p[1]*(1-v)+c.y*v;p[2]=p[2]*(1-v)+c.z*v;}}}
static void textC(const Mask&m,f32 cx,f32 cy,V3 c,f32 a){if(a>0)blit(m,0,m.w,cx-m.w*.5f,cy-m.h*.5f,c,a);}
static void mono(const Atlas&A,const vector<int>&s,f32 x,f32 y,V3 c,f32 a){for(int ch:s){auto it=lower_bound(A.ch.begin(),A.ch.end(),ch);if(it!=A.ch.end()&&*it==ch&&ch!=32)blit(A.m,(int)(it-A.ch.begin())*A.cw,A.cw,x-3,y-A.m.h*.55f,c,a);x+=A.adv;}}
static void shade(f32 cy,f32 sx,f32 sy,f32 a){for(int y=0;y<H;y++){f32 dy=(y-cy)/sy;f32 gy=expf(-dy*dy);if(gy*a<.004f)continue;for(int x=0;x<W;x++){f32 dx=max(0.f,fabsf(x-W*.5f)-sx)/160;f32 k=1-a*gy*expf(-dx*dx);f32*p=&hdr.d[(y*W+x)*3];p[0]*=k;p[1]*=k;p[2]*=k;}}}
static void rect(f32 cx,f32 cy,f32 w,f32 h,V3 c,f32 a){for(int y=max(0,(int)(cy-h/2-1));y<min(H,(int)(cy+h/2+2));y++)for(int x=max(0,(int)(cx-w/2-1));x<min(W,(int)(cx+w/2+2));x++){f32 k=clamp01(w/2+.5f-fabsf(x+.5f-cx))*clamp01(h/2+.5f-fabsf(y+.5f-cy))*a;f32*p=&hdr.d[(y*W+x)*3];p[0]=p[0]*(1-k)+c.x*k;p[1]=p[1]*(1-k)+c.y*k;p[2]=p[2]*(1-k)+c.z*k;}}

// ---------- kamera
struct Cam{V3 o,r,u,f;};
static Cam look(V3 o,V3 t,f32 roll=0){Cam c;c.o=o;c.f=norm(t-o);V3 up={sinf(roll),cosf(roll),0};c.r=norm(cross(up,c.f));c.u=cross(c.f,c.r);return c;}
static inline V3 tov(const Cam&c,V3 p){V3 d=p-c.o;return{dot(d,c.r),dot(d,c.u),dot(d,c.f)};}
struct P{V3 p;f32 K,I,s;}; // goruntu uzayi konum, sicaklik, enerji, dunya boyu

// ========== SAHNELER ==========  u: 0..1 yerel zaman, s=u*12 "yazarin saniyesi"
struct Fig{f32 a,r,k;};static const Fig FG[6]={{.10f,2.0f,1.f},{.80f,2.15f,.92f},{1.42f,2.2f,.62f},{1.95f,2.15f,1.02f},{2.62f,2.05f,.95f},{3.18f,2.1f,.97f}};
static P fire(u32 i,f32 u){ f32 s=u*12;
  static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;f32 e=ss(0,1.2f,u);C=look({-.35f+.7f*e,1.02f-.10f*e,-6.6f+2.5f*e},{0,.98f+.17f*e,0});}
  f32 kindle=ss(.0f,.17f,u),flick=.82f+.18f*vn(s*3.1f,0,0)+.1f*vn(s*7.7f,5,0);f32 a=rnd(i,0);
  if(a<.40f){ // alev
    f32 T=.75f+.75f*rnd(i,1),ph=s/T+rnd(i,2)*7;u32 c=(u32)floorf(ph);f32 g=ph-c;u32 j=hs(i^c*7919u);
    f32 rb=.36f*sqrtf(rnd(j,3)),an=2*PI*rnd(j,4);f32 top=(1.75f-2.6f*rb)*(.65f+.5f*rnd(j,5));f32 y=top*powf(g,1.25f);
    f32 pin=1-.72f*clamp01(y/1.5f);f32 x=cosf(an)*rb*pin,z=sinf(an)*rb*pin;
    f32 n1=vn(y*1.7f-s*2.6f,x*2+3,s*.5f),n2=vn(y*1.7f-s*2.6f+40,z*2,s*.5f),n3=vn(y*4-s*5,x*5,z*5);
    f32 w=.05f+.27f*y;x+=n1*w+n3*w*.28f;z+=n2*w-n3*w*.2f;
    f32 fil=ss(-.45f,.55f,vn(x*6.5f,y*2.6f-s*4.2f,z*6.5f)+.35f*vn(x*15,y*6-s*9,z*15));
    f32 core=1-clamp01(rb/.36f)*.6f;f32 I=powf(1-g,1.2f)*ss(0,.08f,g)*(.05f+1.15f*fil*fil)*core;
    f32 k=.12f+.88f*kindle;V3 p={x*k,.06f+y*k*(.4f+.6f*kindle),z*k};
    return{tov(C,p),1300+1150*core*(1-g)*fil,I*1.55f*flick*(.15f+.85f*kindle),.012f};}
  if(a<.412f){ // kivilcim
    f32 T=2.2f+3*rnd(i,1),ph=s/T+rnd(i,2)*9;u32 c=(u32)floorf(ph);f32 g=ph-c;u32 j=hs(i^c*104729u);if(rnd(j,9)>.17f)return{{0,0,-1},0,0,0};
    f32 y=.4f+4.8f*g*(.4f+.6f*rnd(j,3)),x=gau(j,4)*.12f,z=gau(j,5)*.12f;x+=(vn(y*.9f-s*.4f,rnd(j,6)*9,1)*.6f+vn(y*3,rnd(j,6)*30,s*.5f)*.12f)*g*1.6f;z+=vn(y*.9f-s*.4f,rnd(j,7)*9,7)*.8f*g;
    return{tov(C,{x,y,z}),1500-350*g,3.2f*powf(1-g,1.5f)*kindle*(.6f+.4f*vn(s*9,(f32)(i&1023),0)),.004f};}
  if(a<.60f){ // zemin
    f32 r=.03f+9.2f*powf(rnd(i,1),1.35f),an=2*PI*rnd(i,2);V3 p={cosf(an)*r,.03f*vn(cosf(an)*r*3,sinf(an)*r*3,0),sinf(an)*r};
    f32 sh=1;for(auto&f:FG){f32 d=fabsf(remainderf(an-f.a,2*PI));if(r>f.r-.15f)sh*=mixf(1,ss(.05f,.17f,d*sqrtf(1.f)),.93f);}
    f32 gr=.35f+1.3f*rnd(i,5)*rnd(i,6);f32 lt=(.75f+.25f*vn(p.x*.8f,p.z*.8f,s*2.4f));
    f32 I=1.1f*r/(r*r+.5f)*powf(1/(1+.10f*r*r),.9f)*gr*sh*lt*flick*kindle*1.25f;return{tov(C,p),1650-60*r,I,.004f};}
  if(a<.82f){ // insanlar: donel profil + uzanan kollar
    int q=(int)(rnd(i,1)*6);const Fig&f=FG[q];f32 b=rnd(i,2);f32 br=.006f*sinf(s*1.3f+q*2.1f);V3 l,nn;f32 wI=1;bool arm=false;
    static const f32 PY[13]={0,.12f,.30f,.48f,.60f,.67f,.725f,.775f,.83f,.90f,.965f,1.015f,1.045f},PR[13]={.30f,.31f,.27f,.235f,.235f,.205f,.120f,.092f,.116f,.133f,.124f,.080f,0};
    if(b<(arm?.90f:1.f)){f32 y=1.045f*rnd(i,3);int k=0;while(k<11&&y>PY[k+1])k++;f32 w=(y-PY[k])/(PY[k+1]-PY[k]);w=clamp01(w);f32 ws=w*w*(3-2*w);f32 r=mixf(PR[k],PR[k+1],ws),dr=(PR[k+1]-PR[k])/(PY[k+1]-PY[k])*6*w*(1-w)*.67f;
      if(k==11){r=.080f*sqrtf(max(0.f,1-w*w));dr=-w*2.5f;}
      f32 ph=2*PI*rnd(i,4),c=cosf(ph),sn=sinf(ph);f32 hd=ss(.74f,.80f,y);f32 dz=mixf(.74f,1.02f,hd);f32 kn=expf(-powf((y-.20f)/.13f,2))*max(0.f,-sn)*(.55f+.45f*fabsf(c)*1.6f);r+=.17f*kn;
      l={c*r*(1-.10f*hd),y,sn*r*dz-.13f*y*y+.02f};nn=norm({c,-dr+.25f*kn*(y>.2f?1.f:-1.f),sn/dz});wI=(r+.02f)/.20f;f32 fold=vn(c*3+q*7,y*2.2f,sn*3);if(!hd)nn=norm(nn+V3{fold*.35f,0,fold*.2f});}
    else{f32 sd=rnd(i,5)<.5f?-1:1;f32 z=2*rnd(i,3)-1,ph=2*PI*rnd(i,4),rr=sqrtf(max(0.f,1-z*z));nn={rr*cosf(ph),rr*sinf(ph),z};l=V3{sd*(.15f-.03f*z),.47f+.03f*z,-.30f}+V3{nn.x*.036f,nn.y*.040f,nn.z*.19f};nn=norm({nn.x/.036f,nn.y/.04f,nn.z/.19f});wI=.55f;}
    l.y+=br*l.y;l=l*(f.k*1.06f);f32 ca=cosf(f.a),sa=sinf(f.a);auto rot=[&](V3 v){return V3{v.x*-sa+v.z*ca,v.y,v.x*ca+v.z*sa};};V3 wp=rot(l)+V3{ca*f.r,0,sa*f.r},wn=rot(nn);
    V3 toC=norm(C.o-wp);f32 nc=dot(wn,toC);if(nc<.02f)return{{0,0,-1},0,0,0};V3 lf=V3{0,.55f+.1f*vn(s*3,1,1),0}-wp;f32 d2=dot(lf,lf);f32 di=dot(wn,norm(lf));di=di>0?di:0;
    f32 fre=powf(1-nc,2.f);f32 I=di*di*(.55f+fre*2.2f)*2.6f/d2*flick*kindle*wI*(.6f+.8f*rnd(i,8))*(.7f+.6f*vn(l.x*22,l.y*22,l.z*22+q)*.5f+.15f);return{tov(C,wp),1580,I*.95f,.002f};}
  // gokyuzu
  f32 th=2*PI*rnd(i,1),el=asinf(rnd(i,2));V3 d={cosf(el)*cosf(th),sinf(el),cosf(el)*sinf(th)};f32 band=dot(d,norm({.55f,.62f,-.35f}));
  bool mw=rnd(i,3)<.72f;f32 I;if(mw){f32 w=expf(-band*band*26)*(.35f+1.1f*clamp01(.5f+1.3f*fbm(d.x*4,d.y*4,d.z*4,3)));if(rnd(i,4)>w)I=0;else I=.075f;}
  else I=rnd(i,4)<.13f?.10f/(.03f+rnd(i,5)*1.2f)*(.75f+.25f*vn(s*2+rnd(i,6)*99,i&255,0)):0;
  f32 r1=s*.004f;d={d.x*cosf(r1)-d.z*sinf(r1),d.y,d.x*sinf(r1)+d.z*cosf(r1)};
  return{tov(C,C.o+d*400),mw?4200.f:3200+7000*rnd(i,7),min(I*(mw?5.f:7.f),16.f)*ss(.02f,.30f,u),.0f};}

static P wheat(u32 i,f32 u){f32 s=u*12;static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;C=look({-.9f+1.2f*u,1.22f+.06f*u,-1.2f+1.5f*u},{.5f,1.50f,12});}
  f32 a=rnd(i,0);
  if(a<.045f){f32 q=sqrtf(rnd(i,1)),r=25*q,an=2*PI*rnd(i,2);f32 y=9+r*sinf(an)+15*u;return{tov(C,{16+r*cosf(an),y,190}),1750+450*u+300*sqrtf(1-q*q),y<2.2f?0:(1.1f+1.5f*sqrtf(1-q*q))*1.55f*(.75f+.25f*ss(0,14,y)),.45f};}
  if(a<.06f){f32 z=2+18*rnd(i,1),x=(rnd(i,2)*2-1)*(4+z*.5f),y=.7f+1.6f*rnd(i,3);x+=s*.25f+vn(y+s*.3f,z,rnd(i,4)*50)*.8f;y+=vn(x*.7f,z+s*.4f,rnd(i,4)*60)*.35f;return{tov(C,{x,y,z}),2500,.75f*ss(.45f,.8f,u),.006f};}
  u32 st=(u32)(rnd(i,1)*15000);f32 zz=powf(rnd(st,11),1.9f);f32 z=.4f+38*zz,x=(rnd(st,12)*2-1)*(3.2f+z*1.05f);x+=.1f*sinf(z*3);
  bool hero=rnd(i,41)<.20f;if(hero){st=90000+(u32)(rnd(i,42)*130);z=1.35f+3.6f*rnd(st,11);x=(rnd(st,12)*2-1)*(.6f+z*1.0f);}
  f32 dist=sqrtf(x*x+(z-5)*(z-5));f32 g=ss(0,.42f,u-.012f*dist-.05f*rnd(st,14)-.03f);f32 ht=(hero?.98f+.42f*rnd(st,15):.86f+.24f*rnd(st,15))*g;
  f32 wv=vn(x*.22f-s*.55f,z*.22f-s*.2f,1)*.30f+vn(x*.9f-s*1.6f,z*.9f,4)*.09f;f32 b=rnd(i,2);f32 h,ox=0,oy=0,I,K=2150;
  if(b<.42f){h=rnd(i,3)*.84f;I=.10f+.55f*h*h;}
  else{h=.82f+.18f*rnd(i,3);f32 sd=rnd(i,4)<.5f?-1:1;if(b<.78f){f32 q=fr((h-.82f)*38.f)-.5f;ox=sd*(.021f*(1-1.1f*fabsf(q)))*(1.25f-(h-.82f)*4)*sqrtf(rnd(i,6));I=.62f+.5f*rnd(i,7);K=2350;}
    else{f32 q=rnd(i,5);{f32 hh=floorf((h-.82f)*38.f);h=.82f+hh/38.f;ox=sd*(.014f+.045f*q);oy=.15f*q;}I=.50f*(1-q*.7f);K=2500;}}
  f32 bend=(wv+.10f)*h*h*g;V3 p={x+bend+ox*g,(h*ht-.4f*bend*bend+oy*g),z+wv*.3f*h*h};
  f32 fog=expf(-z*.030f);return{tov(C,p),K,I*fog*(.75f+.5f*rnd(st,16))*(hero?.95f:.80f)*(.6f+.5f*u),.0028f};}

static P tablet(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;f32 a=-.62f+.50f*u;C=look({sinf(a)*2.75f,-.55f+.40f*u,-cosf(a)*(2.75f-.55f*u)},{-.30f*(1-u),-.10f,0});}
  u32 n=tabl.size()/5,j=(u32)(rnd(i,0)*n)%n;f32*q=&tabl[j*5];f32 o=q[3],w=ss(0,.05f,u*1.35f-.06f-o);bool ink=q[4]>.02f||q[2]>.26f;
  f32 fresh=expf(-powf((u*1.35f-.09f-o)*11,2));f32 I=q[2];if(ink)I=mixf(.07f,I,w)*(1+2.6f*fresh);
  f32 lamp=.62f+.38f*vn(q[0]*.9f,q[1]*.9f,u*9);
  return{tov(C,{q[0]*1.02f,q[1]*1.02f,.03f*q[4]*w}),2500+300*fresh,I*1.25f*lamp,.0022f};}

static P press(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;static thread_local f32 gy;if(u!=cu){cu=u;f32 e=powf(clamp01(u),1.5f);f32 d=.62f*powf(44.f,e);gy=0;C=look({-.12f*d*e,-.62f*d*e+.18f*(1-e),-d*(1-.25f*e)},{0,.40f*(1-e)+.15f*d*e,0},-.10f*e);}
  f32 a=rnd(i,0);int gx=0,gyy=0;if(a>.22f){f32 q=rnd(i,1);f32 R=1.2f+17*powf(q,1.7f),an=2*PI*rnd(i,2);gx=(int)roundf(cosf(an)*R);gyy=(int)roundf(sinf(an)*R*.85f+3*q);}
  u32 n=page.size()/2,j=(u32)(rnd(i,3)*n)%n;f32 x=page[j*2],y=page[j*2+1];f32 rd=sqrtf((f32)(gx*gx+gyy*gyy));f32 on=ss(0,.05f,u-.028f*rd);
  V3 p={x+gx*1.62f,y+gyy*2.2f,(1-on)*-2.5f+.05f*vn(gx*3.3f,gyy*2.1f,u*8)};
  bool bg=rnd(i,5)<.13f;if(bg){p.x=gx*1.62f+(rnd(i,6)*2-1)*.74f;p.y=gyy*2.2f+(rnd(i,7)*2-1)*1.03f;}
  return{tov(C,p),3100+500*rnd(gx*37+gyy,9),(bg?.12f:.82f)*on*(a>.22f?1.35f:mixf(1.f,.10f,ss(.25f,.8f,u))),.0016f};}

static P cityN(u32 i,f32 u){f32 s=u*12;static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;C=look({-3.5f+5*u,1.75f+.9f*u,-7+7*u},{0,.55f+.5f*u,9},.05f-.10f*u);}
  f32 a=rnd(i,0);f32 R=1+44*powf(rnd(i,1),1.12f),an=2*PI*rnd(i,2);f32 x=cosf(an)*R,z=sinf(an)*R+6;f32 on=ss(0,.05f,u*1.5f-.018f*sqrtf(x*x+z*z)-.03f*rnd(hs((int)floorf(x)*131+(int)floorf(z)),3)+.02f);
  if(a<.27f){ // sokak
    bool ax=rnd(i,3)<.5f;f32 big=rnd(i,4)<.3f?4.f:1.f;f32 mv=s*(.25f+.5f*rnd(i,5))*(rnd(i,6)<.5f?-1:1);
    if(ax){z=roundf(z/big)*big+(mv>0?.05f:-.05f);x+=rnd(i,7)<.4f?mv:0;}else{x=roundf(x/big)*big+(mv>0?.05f:-.05f);z+=rnd(i,7)<.4f?mv:0;}
    return{tov(C,{x,0,z}),big>1?2700.f:3400.f,(big>1?1.0f:.30f)*on,.010f};}
  f32 bx=floorf(x*2)/2+.25f,bz=floorf(z*2)/2+.25f;u32 b=hs((int)(bx*4)*92821+(int)(bz*4)*31);f32 dc=sqrtf(bx*bx+(bz-8)*(bz-8));f32 ht=.10f+powf(rnd(b,1),2.6f)*4.6f*expf(-dc*dc*.011f)+.40f*rnd(b,2);
  f32 fx=(rnd(i,3)*2-1),fz=(rnd(i,4)*2-1);if(rnd(i,5)<.5f)fx=fx>0?1:-1;else fz=fz>0?1:-1;f32 y=rnd(i,6)*ht;y=roundf(y/.055f)*.055f;fx=roundf(fx*4)/4;fz=roundf(fz*4)/4;
  u32 w=hs(b+(int)(y*40)*977+(int)(fx*4+9)*31+(int)(fz*4+9)*57);f32 lit=rnd(w,1)<.42f?1:.03f;
  return{tov(C,{bx+fx*.17f,y,bz+fz*.17f}),3300+3400*rnd(w,2),lit*1.9f*on*(.7f+.5f*y),.005f};}

static P bits(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;C=look({-14+18*u,-13+9*u,-20+4*u},{2+3*u,1,0},.22f-.25f*u);}
  int x=(int)(rnd(i,0)*128)-64,y=(int)(rnd(i,1)*80)-40;int st=(int)(u*34);int v=((x+64)^(y+64+st))&63;bool on=v<(st*3+10)%64;bool ed=((x+64)&(y+64+st)&31)==0;
  f32 g=.20f;V3 p={x+gau(i,2)*g*.6f,y+gau(i,3)*g*.6f,(on?-.6f:0.f)};f32 I=ed?1.7f:on?.62f:.05f;return{tov(C,p),ed?5600.f:4300.f,I,.05f};}

static P globe(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;static thread_local f32 A;if(u!=cu){cu=u;A=.95f-.40f*u;C=look({0,1.45f-.1f*u,-2.95f+.5f*u},{0,-.10f,0},.10f);}
  auto R=[&](V3 v){f32 c=cosf(A),sn=sinf(A);return V3{v.x*c-v.z*sn,v.y,-(v.z*c+v.x*sn)};};
  f32 a=rnd(i,0);V3 p;f32 I,K=5600,occ;
  if(a<.42f){u32 n=land.size()/3,j=(u32)(rnd(i,1)*n)%n;p={land[j*3],land[j*3+1],land[j*3+2]};I=.62f;}
  else if(a<.90f){u32 n=city.size()/3;u32 e=(u32)(rnd(i,1)*420);u32 c1=hs(e*3+1)%n,c2=rnd(e,5)<.35f?0:hs(e*7+2)%n;if(c1==c2)c1=(c1+1)%n;V3 A1={city[c1*3],city[c1*3+1],city[c1*3+2]},B1={city[c2*3],city[c2*3+1],city[c2*3+2]};
    f32 t=rnd(i,2);f32 om=acosf(max(-1.f,min(1.f,dot(A1,B1))));f32 so=sinf(om)+1e-4f;p=A1*(sinf((1-t)*om)/so)+B1*(sinf(t*om)/so);p=p*(1+.34f*om/PI*4*t*(1-t)*.9f);
    f32 pu=fr(u*2.2f+rnd(e,6));f32 d=t-pu;d-=roundf(d);I=(.17f+2.4f*expf(-d*d*160))*ss(0,.25f,u*1.8f-rnd(e,7)*.9f+.25f);K=7200;}
  else{f32 q=rnd(i,1)*2*PI;if(rnd(i,2)<.5f){f32 la=((int)(rnd(i,3)*11)-5)*PI/12;p={cosf(la)*cosf(q),sinf(la),cosf(la)*sinf(q)};}else{f32 lo=(int)(rnd(i,3)*24)*PI/12;p={sinf(q)*cosf(lo),cosf(q),sinf(q)*sinf(lo)};}I=.10f;}
  V3 w=R(p);V3 v=C.o-w;V3 nn=norm(w);f32 fc=dot(nn,norm(v));f32 rr=dot(w,w);bool hid=false;{V3 d=norm(w-C.o);f32 b=dot(C.o,d),c=dot(C.o,C.o)-.985f;f32 D=b*b-c;if(D>0){f32 t0=-b-sqrtf(D);if(t0<sqrtf(dot(w-C.o,w-C.o))-.03f)hid=true;}}
  occ=hid?.05f:1;if(!hid&&rr<1.01f)occ*=.6f+.9f*powf(1-clamp01(fc),2);return{tov(C,w),K,I*occ,.003f};}

static V3 nodeP(int l,int k){f32 g=11;return{(l-3)*2.6f,((k/11)-5)*.62f+.12f*rnd(k*7+l,1),((k%11)-5)*.62f+.12f*rnd(k*7+l,2)};}
static P neural(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;f32 a=-.75f+.55f*u;C=look({sinf(a)*11.5f,2.6f-1.4f*u,-cosf(a)*11.5f+2*u},{0,0,0},.04f);}
  f32 a=rnd(i,0);if(a<.22f){int l=(int)(rnd(i,1)*7),k=(int)(rnd(i,2)*121);V3 p=nodeP(l,k)+V3{gau(i,3)*.03f,gau(i,4)*.03f,gau(i,5)*.03f};f32 act=powf(rnd(hs(l*991+k)+(u32)(u*6),3),4);f32 wv=expf(-powf(l-u*9+1,2)*.7f);return{tov(C,p),7800,.25f+4.2f*act*(.3f+wv),.012f};}
  u32 e=(u32)(rnd(i,1)*2600);int l=(int)(rnd(e,2)*6);V3 A=nodeP(l,(int)(rnd(e,3)*121)),B=nodeP(l+1,(int)(rnd(e,4)*121));f32 t=rnd(i,2);f32 X=l+t;f32 wv=expf(-powf(X-u*9+1,2)*2.2f);f32 w=powf(rnd(e,5),3);
  return{tov(C,mix(A,B,t)),7000+3000*w,(.10f+.5f*w)*(.55f+3.2f*wv),.003f};}

static P galaxy(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;C=look({.4f,6.6f-.5f*u,-9.2f+.6f*u},{-1.1f,-1.1f,.5f},.25f);}
  u32 w=(u32)(rnd(i,0)*1500);u32 id=hs(w)%NW;u32 j=(u32)(rnd(i,1)*700)%700;f32*q=&words[(id*700+j)*2];f32 r=.25f+8.5f*powf(rnd(w,1),.75f);f32 an=(int)(rnd(w,2)*3)*2*PI/3+1.9f*logf(r+.4f)+gau(w,3)*.32f-u*.55f/(.5f+r*.4f);
  f32 sz=.13f+.17f*rnd(w,4)*(.4f+r*.12f);V3 c={cosf(an)*r,gau(w,5)*.28f*expf(-r*.12f),sinf(an)*r};V3 p=tov(C,c);p.x+=q[0]*sz;p.y+=q[1]*sz;return{p,8500+5000*rnd(w,6),(.35f+1.0f*expf(-r*.35f))*.9f,.004f};}

static P promptS(u32 i,f32 u){static thread_local f32 cu=-1;static thread_local Cam C;if(u!=cu){cu=u;C=look({0,0,-1.30f-.35f*u},{0,0,0},0);}
  u32 e=(u32)(powf(rnd(i,0),1.6f)*7);u32 n=prom.size()/2,j=(u32)(rnd(i,1)*n)%n;f32 k=powf(2.3f,(f32)e);V3 p={prom[j*2]*k,prom[j*2+1]*k,e*1.5f};return{tov(C,p),11000,e?.34f:.95f,.0012f};}

static P recur(u32 i,f32 u){ // ic ice cerceveler
  f32 e=rnd(i,0)*16;int n=(int)e;f32 k=powf(.72f,n-u*4+(-3));f32 t=rnd(i,1)*4;f32 x,y;f32 q=fr(t)*2-1;switch((int)t){case 0:x=q;y=1;break;case 1:x=1;y=q;break;case 2:x=q;y=-1;break;default:x=-1;y=q;}
  x*=1.78f;f32 an=(n-u*4)*.13f;f32 c=cosf(an),s=sinf(an);V3 p={(x*c-y*s)*k,(x*s+y*c)*k,2.1f};if(rnd(i,2)<.45f){int m=(int)(rnd(i,3)*12);f32 yy=.75f-m*.13f;f32 xx=-1.55f+rnd(i,4)*(.5f+2.3f*rnd(m*17+n,5));p={(xx*c-yy*s)*k,(xx*s+yy*c)*k,2.1f};}
  return{p,15000,.8f*min(1.f,k*1.6f),.001f};}

static P irisP(u32 i,f32 u){f32 an=2*PI*rnd(i,0),r=.42f+.58f*sqrtf(rnd(i,1));f32 f=fbm(cosf(an)*26,sinf(an)*26,r*1.4f,3);r+=.04f*f;f32 I=.35f+2.2f*powf(clamp01(.5f+1.2f*f),2);return{{cosf(an)*r*1.05f,sinf(an)*r*1.05f,2.f},19000,I*.8f,.001f};}

static P infall(u32 i,f32 tau){ // t*'a dogru dusus: r ~ tau^.8, aci ~ log tau
  f32 q=tau/.28f;f32 r=(.12f+2.7f*powf(rnd(i,0),.8f))*powf(max(q,1e-5f),.8f);f32 st=floorf(rnd(i,1)*420);f32 an=2*PI*(st+.35f*(rnd(i,4)-.5f))/420;f32 lum=.12f+2.6f*powf(rnd((u32)st,5),4);an+=-1.25f*logf(max(q,1e-4f))+1.1f*logf(r/max(powf(max(q,1e-5f),.8f),1e-4f)+.12f);
  return{{cosf(an)*r,sinf(an)*r,2.f},17000,lum*(.55f+.7f*(1-q)),.001f};}

static const f32 GAIN[12]={1.0f,.95f,1.0f,.95f,1.0f,.9f,.95f,1.0f,.95f,.9f,.85f,.9f};
static P scene(int k,u32 i,f32 u,f32 tau){P p;switch(k){case 0:p=fire(i,u);break;case 1:p=wheat(i,u);break;case 2:p=tablet(i,u);break;case 3:p=press(i,u);break;case 4:p=cityN(i,u);break;case 5:p=bits(i,u);break;case 6:p=globe(i,u);break;case 7:p=neural(i,u);break;case 8:p=galaxy(i,u);break;case 9:p=promptS(i,u);break;case 10:p=recur(i,u);break;case 11:p=irisP(i,u);break;default:p=infall(i,tau);return p;}p.I*=GAIN[k];return p;}

static void at(double t,int&k,f32&u,f32&tau){double ta=max(TS-t,1e-6);tau=(f32)ta;double x=log(ta/SUM)/log(Q);k=(int)floor(x+1e-9);if(k<0)k=0;double a=SUM*pow(Q,k);u=(f32)((a-ta)/(a/3));}
static P particle(u32 i,double t){int k;f32 u,tau;at(t,k,u,tau);int kk=min(k,12);if(k>12)u=1;
  P n=scene(kk,i,u,tau);if(k==0||k>12)return n;
  f32 d=.08f*rnd(i,91),w=.13f+.09f*rnd(i,92);f32 m=clamp01((u-d)/w);if(m>=1)return n;
  P o=scene(kk-1,i,1+u*(f32)Q,tau);if(o.p.z<=.02f||o.I<=0){o.p=norm(V3{gau(i,93),gau(i,94),gau(i,95)*.3f+1})*3.f;o.I=0;o.K=n.K;}
  if(n.p.z<=.02f){n.p={o.p.x*1.5f,o.p.y*1.5f,-1};n.I=0;}
  f32 e=m*m*m*(m*(m*6-15)+10);
  // derinligi oranli tasi, ortada girdap ve ileri atilma
  P r;f32 z=expf(mixf(logf(max(o.p.z,.05f)),logf(max(n.p.z,.05f)),e));f32 ox=o.p.x/max(o.p.z,.05f),oy=o.p.y/max(o.p.z,.05f),nx=n.p.x/max(n.p.z,.05f),ny=n.p.y/max(n.p.z,.05f);
  f32 h=sinf(PI*e);f32 X=mixf(ox,nx,e),Y=mixf(oy,ny,e);f32 a=h*(.55f+.5f*rnd(i,96))*((kk&1)?1:-1);f32 push=1+h*(.55f*rnd(i,97)+.1f);f32 c=cosf(a),sn=sinf(a);f32 q1=vn(X*2.2f+kk*9,Y*2.2f,u*3)*.22f*h,q2=vn(X*2.2f,Y*2.2f+50+kk*9,u*3)*.22f*h;
  r.p={((X*c-Y*sn)*push+q1)*z,((X*sn+Y*c)*push+q2)*z,z};r.K=mixf(o.K,n.K,e);r.I=mixf(o.I,n.I,e)*(1-.35f*h);r.s=mixf(o.s,n.s,e);return r;}

static void drawParticles(double t,f32 gain,f32 shrink=1,f32 cx=W*.5f,f32 cy=H*.5f,bool fireOnly=false,double ft=0){
  double sh=.5/FPS;
  for(u32 i=0;i<(u32)N;i++){P a,b;if(fireOnly){a=fire(i,(f32)(ft/12));b=a;}else{a=particle(i,t);if(a.I<=0||a.p.z<=.03f)continue;b=particle(i,t+sh<TS?t+sh:t);}
    if(a.I<=0||a.p.z<=.03f)continue;f32 ax=cx+a.p.x/a.p.z*SC*shrink,ay=cy-a.p.y/a.p.z*SC*shrink;f32 bx=ax,by=ay;if(b.p.z>.03f&&b.I>0){bx=cx+b.p.x/b.p.z*SC*shrink;by=cy-b.p.y/b.p.z*SC*shrink;}
    if((ax<-60&&bx<-60)||(ax>W+60&&bx>W+60)||(ay<-60&&by<-60)||(ay>H+60&&by>H+60))continue;
    f32 dl=sqrtf((bx-ax)*(bx-ax)+(by-ay)*(by-ay));if(dl>420){f32 q=420/dl;bx=ax+(bx-ax)*q;by=ay+(by-ay)*q;dl=420;}
    int n=1+min((int)(dl*.7f),40);f32 rad=min(a.s/a.p.z*SC*shrink,44.f);V3 c=bb(a.K)*(a.I*gain/n);
    f32 j=rnd(i,99);for(int k=0;k<n;k++){f32 q=(k+j)/n;splat(ax+(bx-ax)*q,ay+(by-ay)*q,rad,c);}}}

// ========== KARA DELIK ==========
static V3 star(V3 d){V3 o={0,0,0};for(int L=0;L<2;L++){f32 S=L?95:48;V3 q=d*S;int X=(int)floorf(q.x),Y=(int)floorf(q.y),Z=(int)floorf(q.z);u32 h=hs((u32)X*73856093u^(u32)Y*19349663u^(u32)Z*83492791u^(L*77u));if((h&1023)>26)continue;V3 c={X+.3f+.4f*rnd(h,1),Y+.3f+.4f*rnd(h,2),Z+.3f+.4f*rnd(h,3)};V3 e=q-c;f32 b=expf(-dot(e,e)*(L?46:70))*powf(rnd(h,4),4)*2.6f;o=o+bb(2600+7000*rnd(h,5))*b;}
  f32 g=dot(d,norm({.2f,.75f,.55f}));f32 m=expf(-g*g*14)*clamp01(.45f+1.4f*fbm(d.x*3.2f,d.y*3.2f,d.z*3.2f,4));o=o+bb(3300)*(m*.016f);return o;}
static void disk(f32 x,f32 z,V3 dir,f32 tm,V3&c,f32&al,f32 fade){f32 r=sqrtf(x*x+z*z);al=0;c={0,0,0};if(r<2.9f||r>12.5f)return;f32 an=atan2f(z,x);f32 om=1.15f/powf(r,1.5f);f32 a=an-om*tm*1.6f;f32 lr=logf(r)*9;
  f32 ca=cosf(a),sa=sinf(a);f32 n=fbm(lr*1.25f,ca*2.3f+7,sa*2.3f,4)*1.25f+.55f*fbm(lr*4.2f,ca*4.6f,sa*4.6f+3,3);f32 den=clamp01(.46f+1.05f*n);den*=den;
  f32 e=ss(2.9f,3.25f,r)*(1-ss(5.8f,12.2f,r));f32 v=sqrtf(.5f/(r-1));V3 vel={-sinf(an)*v,0,cosf(an)*v};f32 g=sqrtf(1-v*v)/(1+dot(vel,dir))*sqrtf(1-1/r)*1.25f; // dir: isinin (kameradan cikan) yonu; foton -dir
  f32 T=3500*powf(3/r,.75f)*mixf(1,g,.8f);f32 I=5.2f*powf(3/r,2.4f)*powf(g,2.6f);c=bb(max(T,1000.f))*(I*(.10f+1.25f*den)*fade);al=clamp01(e*(.35f+.75f*den));c=c*e;}
static void blackhole(double t,f32 gain){f32 tb=(f32)(t-TS);f32 e=ss(0.5f,15.f,tb);f32 D=mixf(27,11.2f,powf(ss(0,15.5f,tb),.8f));f32 el=mixf(.085f,1.45f,ss(5.2f,14.2f,tb)),az=.5f+.055f*tb;f32 roll=mixf(-.20f,.0f,e);
  V3 o={D*cosf(el)*sinf(az),D*sinf(el),-D*cosf(el)*cosf(az)};V3 f=norm(o*-1);V3 up={0,1,0};V3 r=norm(cross(up,f));V3 u=cross(f,r);V3 r2=r*cosf(roll)+u*sinf(roll),u2=u*cosf(roll)-r*sinf(roll);
  const int SS=2,B=16;vector<f32>row(W*3);
  for(int y=0;y<H;y++){fill(row.begin(),row.end(),0.f);
    for(int sy=0;sy<SS;sy++)for(int x0=0;x0<W*SS;x0+=B){
      alignas(64) f32 px[B],py[B],pz[B],vx[B],vy[B],vz[B],h2[B],oy[B],ox[B],oz[B],r2v[B];int al[B];f32 cr[B]={0},cg[B]={0},cb[B]={0},tr[B];V3 d0[B];
      for(int k=0;k<B;k++){f32 sx=((x0+k+.5f)/SS-W*.5f)/SC,syy=-((y+(sy+.5f)/SS)-H*.5f)/SC;V3 d=norm(f+r2*sx+u2*syy);px[k]=o.x;py[k]=o.y;pz[k]=o.z;vx[k]=d.x;vy[k]=d.y;vz[k]=d.z;V3 c=cross(o,d);h2[k]=dot(c,c);al[k]=1;tr[k]=1;
        // kure disindaki kismi dogrudan gec
        f32 b=dot(o,d),cc=dot(o,o)-14*14.f;if(cc>0){f32 q=b*b-cc;if(q>0&&-b-sqrtf(q)>0){f32 s=-b-sqrtf(q);px[k]+=d.x*s;py[k]+=d.y*s;pz[k]+=d.z*s;}}}
      for(int st=0;st<190;st++){int any=0;
        #pragma omp simd reduction(|:any)
        for(int k=0;k<B;k++){ox[k]=px[k];oy[k]=py[k];oz[k]=pz[k];f32 q=px[k]*px[k]+py[k]*py[k]+pz[k]*pz[k];f32 rr=sqrtf(q);f32 dt=rr<1.02f?0.f:(.055f*rr+.09f*(rr>3?rr-3:0.f)*.5f);dt=al[k]?dt:0;f32 g=-1.5f*h2[k]/(q*q*rr);
          f32 hx=vx[k]+px[k]*g*dt*.5f,hy=vy[k]+py[k]*g*dt*.5f,hz=vz[k]+pz[k]*g*dt*.5f;px[k]+=hx*dt;py[k]+=hy*dt;pz[k]+=hz*dt;f32 q2=px[k]*px[k]+py[k]*py[k]+pz[k]*pz[k];f32 r1=sqrtf(q2);f32 g2=-1.5f*h2[k]/(q2*q2*r1);
          vx[k]=hx+px[k]*g2*dt*.5f;vy[k]=hy+py[k]*g2*dt*.5f;vz[k]=hz+pz[k]*g2*dt*.5f;r2v[k]=q2;any|=al[k];}
        if(!any)break;
        for(int k=0;k<B;k++)if(al[k]){ if(r2v[k]<1.05f){al[k]=0;tr[k]=0;continue;}
          if(oy[k]*py[k]<0&&r2v[k]<170){f32 s=oy[k]/(oy[k]-py[k]);V3 c;f32 a;f32 X=ox[k]+(px[k]-ox[k])*s,Z=oz[k]+(pz[k]-oz[k])*s;disk(X,Z,norm({vx[k],vy[k],vz[k]}),tb,c,a,1);cr[k]+=tr[k]*c.x;cg[k]+=tr[k]*c.y;cb[k]+=tr[k]*c.z;tr[k]*=1-a;if(tr[k]<.01f){al[k]=0;tr[k]=0;}}
          if(r2v[k]>205&&px[k]*vx[k]+py[k]*vy[k]+pz[k]*vz[k]>0)al[k]=0;}}
      for(int k=0;k<B;k++){if(tr[k]>.01f){V3 s=star(norm({vx[k],vy[k],vz[k]}));cr[k]+=s.x*tr[k];cg[k]+=s.y*tr[k];cb[k]+=s.z*tr[k];}int X=(x0+k)/SS;f32 q=gain/(SS*SS);auto lim=[](f32 v){return v/(1+v*.035f);};row[X*3]+=lim(cr[k])*q;row[X*3+1]+=lim(cg[k])*q;row[X*3+2]+=lim(cb[k])*q;}}
    f32*p=&hdr.d[y*W*3];for(int x=0;x<W*3;x++)p[x]+=row[x];}}

// ========== GOZ ==========
struct EyeS{f32 cx,cy,Ri,rp,open,a;};
static f32 pulse(double t,double a,double b,double f1=.6,double f2=.6){return ss(a,a+f1,t)*(1-ss(b-f2,b,t));}
static f32 blinkAt(double t,double t0){f32 x=(f32)(t-t0);if(x<0||x>.42f)return 0;return x<.13f?ss(0,.13f,x):1-ss(.17f,.42f,x);}
static EyeS eyeState(double t){EyeS e;f32 z=0;if(t>83.2){z=(f32)((t-83.2)/2.9);z=z*z*(1+z*.6f);}f32 S=expf(z*2.2f);f32 dil=ss(60.4f,62.0f,t);e.Ri=mixf(560,578,ss(57,84,t))*S;f32 ra=mixf(.372f,.655f,dil)+.022f*ss(69.8f,71.5f,t)+.006f*vn((f32)t*1.3f,0,0)+.004f*vn((f32)t*3.1f,8,0);e.rp=e.Ri*ra;
  f32 sx=0,sy=0;double T[]={57.6,58.5,59.9,64.3,69.2,73.9,79.3};f32 X[]={9,-14,0,5,-4,3,0},Y[]={-5,6,0,-3,2,3,0};f32 px=0,py=0;for(int k=0;k<7;k++){f32 m=ss(0,.055f,(f32)(t-T[k]));px=mixf(px,X[k],m);py=mixf(py,Y[k],m);}sx=px+1.2f*vn((f32)t*2.1f,3,0);sy=py+1.2f*vn((f32)t*2.3f,9,0);
  f32 calm=1-ss(83,84,t);e.cx=W*.5f+sx*calm;e.cy=H*.5f+sy*calm;f32 b=max(max(blinkAt(t,59.35),blinkAt(t,64.45)),max(blinkAt(t,73.8),blinkAt(t,79.25)));e.open=1-b;e.a=ss(55.9f,58.9f,t);return e;}
static void eye(double t,const EyeS&e,f32 alpha){f32 S=e.Ri/560;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){f32 dx=(x+.5f-e.cx),dy=(y+.5f-e.cy);f32 r=sqrtf(dx*dx+dy*dy);f32 R=r/e.Ri;f32 ux=(x+.5f-W*.5f)/(S*W*.5f),uy=(y+.5f-H*.5f)/(S*560);
    // kapaklar
    f32 up=mixf(.96f,-.93f,e.open)+.34f*ux*ux+.05f*ux,lo=.985f-.17f*ux*ux+.015f*ux;f32 wu=(uy-up)*560,wl=(lo-uy)*560;f32 in=clamp01(wu*.5f+.5f)*clamp01(wl*.5f+.5f);V3 c={0,0,0};
    if(in>0){f32 ca=dx/max(r,1e-3f),sa=dy/max(r,1e-3f);f32 pr=e.rp*(1+.0035f*vn(ca*7,sa*7,2)+.0022f*vn(ca*23,sa*23,5));
      // iris: 0..1 pupilden kenara
      V3 iris={0,0,0};if(r>pr-3*S-1&&R<1.05f){
      f32 q=clamp01((r-pr)/(e.Ri-pr));f32 lx=-.55f,ly=-.62f;f32 caus=.62f+.62f*clamp01(-(ca*lx+sa*ly)*.75f+.45f);
      f32 wr=.05f*vn(ca*6,sa*6,q*2.5f);f32 A1=fbm(ca*46+wr*34,sa*46+wr*20,q*1.0f+3,4),A2=fbm(ca*120+wr*40,sa*120,q*2.0f+9,3),A3=vn(ca*8,sa*8,q*3);
      f32 fib=clamp01(.46f+.95f*A1+.62f*A2);f32 col=.24f+.035f*vn(ca*7,sa*7,1);f32 coll=expf(-powf((q-col)/.055f,2));f32 cr=ss(.18f,.5f,fbm(ca*11,sa*11,q*4.2f,2)+.12f)*ss(.2f,.4f,q)*(1-ss(.7f,.95f,q));
      V3 in1={.74f,.27f,.055f},mid={.30f,.155f,.060f},out={.095f,.078f,.052f};V3 ic=q<.4f?mix(in1,mid,ss(0,.4f,q)):mix(mid,out,ss(.4f,1.f,q));f32 br=(.13f+1.25f*fib*fib+.35f*fib)*(1-.62f*cr)*(1+.60f*coll)*(1+.18f*A3);
      br*=1-.86f*ss(.78f,1.0f,q);br*=ss(0,.05f,q)*.75f+.25f;br*=caus;iris=ic*(br*1.55f);
      }
      // ak
      f32 sr=r/S/560;f32 shd=clamp01(1.30f-.36f*sr*sr);f32 vein=0;if(R>1.25f){f32 vn1=fabsf(fbm(dx/S*.0052f+3,dy/S*.0085f,1,4));f32 vn2=fabsf(fbm(dx/S*.012f+30,dy/S*.017f,4,3));vein=(1-ss(0,.032f,vn1))*.55f+(1-ss(0,.03f,vn2))*.3f;vein*=ss(1.25f,1.85f,R)*.55f;}
      f32 sx=dx/S/960;f32 cy=1-.80f*ss(.45f,1.05f,fabsf(sx));V3 sc={.47f,.395f,.335f};sc=mix(sc,V3{.40f,.17f,.115f},clamp01(vein*.55f+.30f*ss(.55f,1.05f,fabsf(sx))))*(shd*.44f*cy*(1+.10f*fbm(dx/S*.006f,dy/S*.006f,7,3))*(1-.18f*sx));
      f32 lim=ss(.955f,1.045f,R);V3 v=mix(iris,sc,lim);f32 pm=clamp01((pr-r)*.45f/S+.5f);v=v*(1-pm);
      // kapak golgesi, kirpik golgesi
      f32 sh=ss(-10,230,wu)*.90f+.10f;sh*=.35f+.65f*ss(-4,110,wl);v=v*sh;
      // kornea parlamasi: yumusak pencere
      f32 hx=(dx/S+232),hy=(dy/S+262);f32 rx=hx*.94f+hy*.34f,ry=-hx*.34f+hy*.94f;ry+=rx*rx*.0011f;f32 g=ss(62,34,fabsf(rx))*ss(40,17,fabsf(ry));f32 g2=expf(-(hx*hx+hy*hy)/52000.f);v=v+V3{1.0f,.93f,.84f}*(g*1.05f*ss(0,60,wu)+g2*.016f);
      f32 wet=expf(-powf((wl-7)/5.f,2))*.10f*(.55f+.45f*vn(x*.006f,3,0))*(1-ss(.5f,1.f,fabsf(ux)));v=v+V3{1,.82f,.66f}*wet;c=v*in;}
    // deri: neredeyse karanlik
    {f32 sk=0;if(wu<0)sk=.050f*expf(wu/90)*ss(0,-14,wu)+.006f;else if(wl<0)sk=.075f*expf(wl/70)*(.35f+.65f*ss(0,-10,wl));f32 tx=1+.55f*fbm(x*.05f,y*.05f,1,4);c=c+V3{1,.56f,.36f}*(sk*tx*(1-in));}
    f32 vg=1-.55f*ss(.55f,1.25f,fabsf(ux));f32*p=&hdr.d[(y*W+x)*3];p[0]=p[0]*(1-alpha)+c.x*vg*alpha;p[1]=p[1]*(1-alpha)+c.y*vg*alpha;p[2]=p[2]*(1-alpha)+c.z*vg*alpha;}}

// ========== SAYAC ==========
static string counter(double tau){static const double A[][2]={{36,1e6},{24,12000},{16,5000},{10.6667,576},{7.1111,147},{4.7407,81},{3.1605,36},{2.107,14},{1.4047,9},{.9364,4},{.6243,1.0},{.4162,1/12.},{.2775,1/365.},{.185,1/8760.},{.123,1/525600.},{.05,1/3.15e7}};
  int n=16;double y;if(tau>=36)y=1e6;else if(tau<=.05)y=0;else{int i=0;while(i<n-2&&tau<A[i+1][0])i++;double q=(log(tau)-log(A[i+1][0]))/(log(A[i][0])-log(A[i+1][0]));y=exp(mixf(log(A[i+1][1]),log(A[i][1]),q));}
  if(tau>24){ // ilk sahne uzun sure milyonda bekler
    double q=(36-tau)/12;y=1e6*pow(.012,pow(q,6));}
  auto grp=[](long v){string s=to_string(v);for(int i=(int)s.size()-3;i>0;i-=3)s.insert(i,".");return s;};if(y<=0)return "şimdi";
  if(y>=1){long v=(long)(y+.5);if(y>20000)v=v/100*100;return grp(v)+" yıl önce";}if(y*12>=1)return grp((long)(y*12+.5))+" ay önce";if(y*365>=1)return grp((long)(y*365+.5))+" gün önce";if(y*8760>=1)return grp((long)(y*8760+.5))+" saat önce";if(y*525600>=1)return grp((long)(y*525600+.5))+" dakika önce";return grp(max(1L,(long)(y*3.15e7+.5)))+" saniye önce";}

// ========== KARE ==========
static f32 GL[8193];static void glinit(){for(int i=0;i<=8192;i++){f32 q=i/8192.f;f32 s=q*q;s=s<=.0031308f?s*12.92f:1.055f*powf(s,1/2.4f)-.055f;GL[i]=s*255;}}
static u32 FRN;static vector<unsigned char> outb;
static f32 aces(f32 x){x*=.72f;return clamp01((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));}
static void frame(double t){
  for(auto&b:L)b.clear();hdr.clear();V3 tc={1.0f,.93f,.84f};f32 ca=0,bloom=.20f,vig=.42f,expo=1;
  bool part=t>=TP&&t<TS;
  if(part){int k;f32 u,tau;at(t,k,u,tau);f32 g=.52f*760000.f/N;drawParticles(t,g);
    for(int l=NL-1;l>0;l--){blur3(L[l],1);upadd(L[l],hdr,1,1.f/(1<<l));}for(size_t i=0;i<hdr.d.size();i++)hdr.d[i]+=L[0].d[i];
    ca=.0035f*powf(clamp01(1-tau/5),2)+.012f*powf(clamp01(1-tau/.8f),2);bloom=.22f+.10f*clamp01(1-tau/2);}
  if(t>=TS+1.0&&t<59.2)blackhole(t,ss(TS+1.2,TS+4.5,t)*mixf(.60f,.34f,ss(TS+6,TS+12,t)));
  if(t>=55.9&&t<86.3){EyeS e=eyeState(t);
    f32 fl=pulse(t,74.6,79.4,1.4,.7);eye(t,e,e.a);
    if(fl>0){drawParticles(t,.052f*760000.f/N*fl,.30f,e.cx+10,e.cy+e.rp*.545f-62,true,4+(t-74.6));for(int l=NL-1;l>0;l--){blur3(L[l],1);upadd(L[l],hdr,1,1.f/(1<<l));}for(size_t i=0;i<hdr.d.size();i++)hdr.d[i]+=L[0].d[i];}
    struct Q{double a,b;}q[5]={{61.9,64.4},{65.1,69.2},{70.0,73.7},{74.6,79.2},{79.9,83.3}};for(int k=0;k<5;k++){f32 a=pulse(t,q[k].a,q[k].b,.55,.5);if(a>0)textC(EM[k],W*.5f,H*.5f-(k==3?70:0),tc*1.05f,a);}bloom=.10f;vig=.5f;}
  // bloom
  {static vector<Buf> D;if(D.empty()){D.resize(7);int w=W,h=H;for(auto&b:D){w=(w+1)/2;h=(h+1)/2;b.init(w,h);}}down(hdr,D[0]);for(int i=1;i<7;i++)down(D[i-1],D[i]);for(int i=6;i>=0;i--)blur3(D[i],i>4?3:2);
   static const f32 wt[7]={.20f,.20f,.18f,.15f,.12f,.09f,.06f};for(int i=5;i>=0;i--){for(auto&v:D[i].d)v*=wt[i]/(i==5?1:1);if(i==5)for(auto&v:D[6].d)v*=wt[6];upadd(D[i+1],D[i],1);}upadd(D[0],hdr,bloom*1.6f);}
  // yazilar
  if(t<TP){ // komut
    f32 x0=(W-AP.adv*53)*.5f,y0=H*.5f;string s;for(auto&k:K1)if(k.t<=t)s=k.s;auto cp=u8(s);double te=6.55;f32 fo=1-ss(te,te+.7,t);mono(AP,cp,x0,y0,tc*.95f,fo);
    f32 cx=x0+cp.size()*AP.adv+11,cy=y0-2;bool typ=!K1.empty()&&t>K1[0].t-.1&&t<K1.back().t+.35;bool on=typ||fmod(t,1.06)<.56||t>te-.25;f32 m=ss(te+.1,TP-.05,t);V3 c=mix(tc*1.1f,bb(1500)*.9f,ss(.25f,1.f,m));f32 tx=W*.5f,ty=H*.5f+.92f/6.6f*SC;f32 ar=-150*sinf(PI*m);if(on)rect(mixf(cx,tx,m),mixf(cy,ty,m)+ar*.5f,mixf(17,4,ss(0,.6f,m)),mixf(48,4,ss(0,.6f,m)),c*(1+3*m),1);}
  if(part){int k;f32 u,tau;at(t,k,u,tau);int kk=min(k,12);f32 a=kk==0?ss(.12f,.18f,u)*(1-ss(.965f,1.f,u)):ss(0.04f,.12f,u)*(1-ss(.95f,1.f,u));if(k>=5)a=1;const Mask&m=SM[kk];shade(925,m.w*.5f,86,.90f*(kk?1.f:ss(.1f,.2f,u)));textC(m,W*.5f,900,tc*1.15f,a);auto c=u8(counter(tau));f32 a2=kk==0?ss(.12f,.18f,u):1;mono(AC,c,W*.5f-c.size()*AC.adv*.5f,966,bb(min(1900+260.f*k*k,9000.f))*.62f,a2);}
  if(t>TS+3.4&&t<TS+9.4){f32 a=pulse(t,TS+3.7,TS+8.7,.9,.8);shade(905,HM.w*.5f,80,.88f*a);textC(HM,W*.5f,900,tc*1.1f,a);}
  if(t>86.2){string s;for(auto&k:K2)if(k.t<=t)s=k.s;auto cp=u8(s);f32 x0=(W-AP.adv*27)*.5f,y0=H*.5f;double e=98.6;if(t<e){f32 fi=ss(86.3,86.7,t);mono(AP,cp,x0,y0,tc*.95f,1);bool typ=false;for(auto&k:K2)if(fabs(k.t-t)<.28)typ=true;double z=K2.back().t+.3;bool on=typ||fmod(t-86.3,1.06)<.56;if(t>z)on=fmod(t-z,1.06)<.56;if(on)rect(x0+cp.size()*AP.adv+11,y0-2,17,48,tc*1.1f,fi);}}
  // ton, kenar, gren
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){f32 nx=(x+.5f)/W*2-1,ny=(y+.5f)/H*2-1;f32 r2=nx*nx*.72f+ny*ny*.42f;V3 c;f32*p=&hdr.d[(y*W+x)*3];c={p[0],p[1],p[2]};
    if(ca>1e-4f){f32 k=ca*r2;auto sm=[&](f32 s,int ch){f32 X=W*.5f+(x-W*.5f)*s,Y=H*.5f+(y-H*.5f)*s;int a=max(0,min(W-2,(int)X)),b=max(0,min(H-2,(int)Y));f32 fx=clamp01(X-a),fy=clamp01(Y-b);f32*q=&hdr.d[(b*W+a)*3+ch];return (q[0]*(1-fx)+q[3]*fx)*(1-fy)+(q[W*3]*(1-fx)+q[W*3+3]*fx)*fy;};c.x=sm(1-k,0);c.z=sm(1+k,2);}
    f32 v=1-vig*ss(.25f,1.3f,r2);u32 h=hs((u32)(y*W+x)*2654435761u^FRN*7919u);f32 g=((h&0xffff)+(h>>16))*(1.f/65535.f)-1;
    f32 X1=c.x*v*expo,Y1=c.y*v*expo,Z1=c.z*v*expo;f32 lm=.3f*X1+.6f*Y1+.1f*Z1;f32 ds=.06f+.22f*lm/(lm+2.2f);f32 o[3]={aces(mixf(X1,lm,ds)),aces(mixf(Y1,lm,ds)),aces(mixf(Z1,lm,ds))};f32 lum=o[0]*.3f+o[1]*.6f+o[2]*.1f;f32 ga=.010f+.030f*sqrtf(lum)*(1-lum*.7f);
    for(int k=0;k<3;k++){f32 s=GL[(int)(sqrtf(o[k])*8192.f)]+g*255*ga*.55f+(t>TS&&t<TS+1?-2:0);outb[(y*W+x)*3+k]=(unsigned char)max(0.f,min(255.f,s+.5f));}}}

int main(int c,char**v){ // render fps bas son adim  |  render still t...
  bbinit();glinit();hdr.init(W,H);for(int l=0;l<NL;l++)L[l].init(l?(W>>l)+2:W,l?(H>>l)+2:H);outb.resize(W*H*3);
  for(int i=0;i<13;i++)SM.push_back(ldm("s"+to_string(i)));for(int i=0;i<5;i++)EM.push_back(ldm("e"+to_string(i)));HM=ldm("hole");AP=lda("atl_prompt");AC=lda("atl_count");K1=ldk("keys1");K2=ldk("keys2");tabl=ldb("tablet");page=ldb("page");words=ldb("words");prom=ldb("prompt");land=ldb("land");city=ldb("cities");
  if(!strcmp(v[1],"still")){for(int i=2;i<c;i++){double t=atof(v[i]);FRN=(u32)(t*30);frame(t);char n[64];snprintf(n,64,"out/f_%07.3f.ppm",t);FILE*f=fopen(n,"wb");fprintf(f,"P6 %d %d 255\n",W,H);fwrite(outb.data(),1,outb.size(),f);fclose(f);}return 0;}
  FPS=atof(v[1]);int a=atoi(v[2]),b=atoi(v[3]),s=c>4?atoi(v[4]):1;for(int i=a;i<b;i+=s){FRN=i;frame(i/(double)FPS);fwrite(outb.data(),1,outb.size(),stdout);}}
