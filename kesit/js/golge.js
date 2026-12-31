// Gölgelendiriciler (GLSL ES 3.00)

const BAS = `#version 300 es
precision highp float;
precision highp int;
`;

const GURULTU = `
float kar3(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float gur(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(kar3(i),kar3(i+vec3(1,0,0)),f.x),mix(kar3(i+vec3(0,1,0)),kar3(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(kar3(i+vec3(0,0,1)),kar3(i+vec3(1,0,1)),f.x),mix(kar3(i+vec3(0,1,1)),kar3(i+vec3(1,1,1)),f.x),f.y),f.z); }
`;

// Kesme düzlemleri: xyz normal, w uzaklık; n·x > w olan taraf atılır
const KESME = `
uniform vec4 uD[6]; uniform int uDs;
float disari(vec3 h){ float m=-1e3; for(int i=0;i<uDs;i++) m=max(m,dot(uD[i].xyz,h)-uD[i].w); return m; }
`;

export const KAFATASI_V = `${BAS}
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in float aE; layout(location=3) in float aK; layout(location=4) in float aT;
uniform mat4 uP,uM; uniform mat3 uN; uniform float uZ,uDuman;
out vec3 vH,vV,vN; out vec3 vE;
${KESME}${GURULTU}
void main(){
  vec3 h=aP; vH=h;
  if(uDuman>0.){ float u=clamp(disari(h)*.22,0.,1.);
    vec3 g=vec3(gur(h*.55+vec3(0,uZ*.35,3.)),gur(h*.55+vec3(7.,-uZ*.3,uZ*.1)),gur(h*.55+vec3(uZ*.2,13.,-uZ*.25)))-.5;
    vec3 k=vec3(gur(h*1.7+vec3(uZ*.5,0,0)),gur(h*1.7+vec3(5.,uZ*.4,0)),gur(h*1.7+vec3(0,9.,uZ*.45)))-.5;
    h+=(g*2.6+k*.9)*u; }
  vec4 v=uM*vec4(h,1.); vV=v.xyz; vN=uN*aN; vE=vec3(aE,aK,aT); gl_Position=uP*v; }`;

// uAsama 0: yalnız derinlik, 1: iç katmanlar, 2: en öndeki yüzey, 3: duman
export const KAFATASI_F = `${BAS}
in vec3 vH,vV,vN; in vec3 vE; out vec4 c;
uniform int uAsama; uniform float uZ,uOpak,uGuc;
${KESME}${GURULTU}
void main(){
  float d=disari(vH);
  if(uAsama==3){ if(d<=0.) discard; } else if(d>0.) discard;
  if(uAsama==0){ c=vec4(0); return; }
  vec3 N=normalize(vN),V=normalize(-vV); float nv=abs(dot(N,V)); N*=sign(dot(N,V)+1e-5);
  float f=pow(1.-nv,2.3), kenar=pow(1.-nv,4.);
  float cukur=smoothstep(.06,.62,vE.x), tumsek=smoothstep(.10,.55,-vE.x), dis=step(1.5,vE.z);
  if(uAsama==3){
    float g=gur(vH*1.1+vec3(0,uZ*.5,uZ*.2))*gur(vH*2.6-vec3(uZ*.4,0,0)); float uz=smoothstep(0.,1.2,d);
    float a=pow(1.-nv,3.6)*(.12+3.2*g*g)*(.35+.65*uz)*exp(-max(d-2.,0.)*.035);
    c=vec4(vec3(.36,.56,1.)*a*.55,a*.10)*uOpak; return; }
  vec3 isik=normalize(vec3(-.35,.75,.55)); float s=dot(N,isik)*.5+.5; s=mix(s*s,s,.45);
  vec3 H=normalize(isik+V); float par=pow(max(dot(N,H),0.),42.);
  vec3 taban=mix(vec3(.60,.60,.80),vec3(.90,.89,1.),s);
  if(uAsama==1){
    float a=(.035+.34*f)*mix(1.,1.5,dis); vec3 r=mix(vec3(.62,.64,.92),vec3(1.),f)*(.55+1.1*f+dis*.5);
    c=vec4(r*a,a*.8)*uOpak; return; }
  float ao=vE.y;
  float a=mix(.50,.95,f)*mix(1.,.58,ao)*(1.-.30*cukur)+.22*dis;
  vec3 r=taban*(.46+.74*s)*(1.-.46*ao)*(1.-.62*cukur);
  r+=vec3(.96,.95,1.)*(kenar*1.15+f*.32+tumsek*.20+par*.42);
  r=mix(r,r*1.55+vec3(.26),dis);
  a=clamp(a,0.,1.); c=vec4(r*a*uGuc,a)*uOpak; }`;

export const KESIT_V = `${BAS}
layout(location=0) in vec3 aP; uniform mat4 uP,uM; out vec3 vH,vV; void main(){ vec4 v=uM*vec4(aP,1.); vH=aP; vV=v.xyz; gl_Position=uP*v; }`;

// Kesit yüzeyi. Dört görünüm: 0 MR, 1 bölgeler, 2 ak/gri madde, 3 doku
export const KESIT_F = `${BAS}
precision highp sampler3D; precision highp usampler3D;
in vec3 vH,vV; out vec4 c;
uniform sampler3D tG,tR,tM; uniform usampler3D tB;
uniform vec3 uAlt,uOlcu; uniform ivec3 uIzg; uniform vec3 uRenk[24]; uniform int uGor,uGor0; uniform float uGec,uZ,uOpak;
${KESME}${GURULTU}
vec3 bR; float bBeyin,bDoku,bGoz,bOda;
void bolge(vec3 u){
  vec3 g=u*vec3(uIzg)-.5; ivec3 i=ivec3(floor(g)); vec3 f=fract(g); f=smoothstep(0.,1.,f); bR=vec3(0); bGoz=0.;bOda=0.; float t=0.; vec2 ms=texture(tM,u).rg; bDoku=ms.r; bBeyin=ms.g;
  for(int k=0;k<8;k++){ ivec3 o=ivec3(k&1,(k>>1)&1,k>>2); uint e=texelFetch(tB,clamp(i+o,ivec3(0),uIzg-1),0).r; vec3 w3=mix(1.-f,f,vec3(o)); float w=w3.x*w3.y*w3.z;
    if(e==21u) bGoz+=w; if(e>=18u&&e<=20u) bOda+=w; else if(e>0u&&e<21u){ bR+=uRenk[e]*w; t+=w; } }
  bR=t>.001?bR/t:vec3(.05); }
vec4 gorunum(int g,vec2 mk,vec3 r,float cizgi,float dolgu,vec3 h){
  float m=mk.x; vec4 o=vec4(0); float beyin=smoothstep(.35,.65,bBeyin)*(1.-dolgu);
  if(g==0){
    float l=pow(m,1.25); vec3 k=vec3(l*1.12)+vec3(.95,.98,1.10)*smoothstep(.52,.95,m)*.95; k=mix(k,vec3(.62,.66,.70)*pow(m,.8)*1.5,bGoz);
    float a=beyin*mix(.90,.97,smoothstep(.05,.3,m)); o=vec4(k*a,a);
    float y=(1.-beyin)*smoothstep(.4,.6,bDoku)*(1.-dolgu); float ya=y*(.05+.20*m*m); o+=vec4(vec3(.55,.62,.75)*m*ya*1.3,ya)*(1.-o.a);
    float ka=dolgu*.66; vec3 kr=mix(vec3(.20,.145,.085),vec3(.42,.32,.20),smoothstep(.75,1.,mk.y)); o=o*(1.-ka)+vec4(kr*ka,ka);
    o.rgb+=vec3(1.45,1.12,.66)*cizgi; o.a=max(o.a,cizgi*.9); }
  else if(g==1){
    vec3 k=bR*mix(.42,1.18,smoothstep(.12,.72,m)); k=mix(k,k*.55+vec3(.72,.70,.66),smoothstep(.70,1.,m)*.62); k*=mix(.16,1.,smoothstep(.06,.30,m)); k=mix(k,vec3(.035,.03,.04),smoothstep(.35,.8,bOda));
    k=mix(k,vec3(.78,.80,.74)*(.25+m),bGoz); o=vec4(k*beyin,beyin);
    float y=(1.-beyin)*smoothstep(.45,.6,bDoku)*(1.-dolgu); float ya=y*.14; o+=vec4(vec3(.10,.09,.10)*ya,ya)*(1.-o.a);
    o=o*(1.-dolgu)+vec4(mix(vec3(.74,.58,.40),vec3(1.,.88,.70),smoothstep(.55,.95,mk.y))*dolgu*.98,dolgu*.98); o.rgb*=1.-.80*cizgi*(1.-.3*beyin); o.a=max(o.a,cizgi*.75); }
  else if(g==2){
    float ak=smoothstep(.50,.80,m); vec3 k=mix(vec3(.115,.12,.135)*(.45+1.5*smoothstep(.1,.5,m)),vec3(1.18,1.2,1.26),ak); k*=mix(.08,1.,smoothstep(.04,.26,m)); k=mix(k,vec3(.02),smoothstep(.35,.8,bOda)); k=mix(k,vec3(.7)*m,bGoz);
    o=vec4(k*beyin,beyin); float y=(1.-beyin)*smoothstep(.45,.6,bDoku)*(1.-dolgu); float ya=y*.12; o+=vec4(vec3(.08)*ya,ya)*(1.-o.a);
    o=o*(1.-dolgu)+vec4(mix(vec3(.70,.55,.38),vec3(.98,.86,.68),smoothstep(.55,.95,mk.y))*dolgu*.98,dolgu*.98); o.rgb*=1.-.80*cizgi; o.a=max(o.a,cizgi*.75); }
  else {
    float a=smoothstep(.42,.62,bDoku); vec3 k=pow(r,vec3(1.22,1.38,1.42)); float l=dot(k,vec3(.3,.5,.2)); k=mix(vec3(l),k,1.28)*1.42; k+=vec3(1.05,.72,.44)*smoothstep(.55,.95,m)*smoothstep(.4,.8,bBeyin)*(1.-bGoz)*.55; o=vec4(k*a,a); }
  return o; }
void main(){
  if(disari(vH)>.001) discard;
  vec3 u=(vH-uAlt)/uOlcu; if(any(lessThan(u,vec3(.004)))||any(greaterThan(u,vec3(.996)))) discard;
  bolge(u); vec2 mk=texture(tG,u).rg; vec3 ux=dFdx(u),uy=dFdy(u); float px=length(ux*uOlcu)+1e-5, e=clamp(.05/px,.75,2.);
  float w=max(length(vec2(texture(tG,u+ux*e).g-texture(tG,u-ux*e).g,texture(tG,u+uy*e).g-texture(tG,u-uy*e).g))*.5/e,.006);
  float kal=clamp(.030/px,.55,2.2); float cizgi=1.-smoothstep(kal,kal+1.1,abs(mk.y-.5)/w); cizgi*=smoothstep(.9,2.6,w/px); cizgi*=smoothstep(.2,.5,bDoku);
  float dolgu=smoothstep(.5-w,.5+w,mk.y)*smoothstep(.2,.5,bDoku);
  bool rk=uGor==3||(uGec<1.&&uGor0==3); vec3 r=rk?texture(tR,u).rgb:vec3(0);
  vec4 o=gorunum(uGor,mk,r,cizgi,dolgu,vH);
  if(uGec<1.){ vec4 e=gorunum(uGor0,mk,r,cizgi,dolgu,vH); float n=gur(vH*.9)*.6+gur(vH*3.1)*.4; float t=smoothstep(-.18,.18,uGec*1.36-.18-n); o=mix(e,o,t); o.rgb+=vec3(.5,.7,1.)*exp(-pow((uGec*1.36-.18-n)*14.,2.))*o.a*.55; }
  float bz=smoothstep(uAlt.y+.05,uAlt.y+1.1,vH.y); c=o*uOpak*bz; }`;

// Çizgiler: ekranda sabit kalınlık, yumuşak kenar
export const CIZGI_V = `${BAS}
layout(location=0) in vec2 aK; layout(location=1) in vec3 aA; layout(location=2) in vec3 aB; layout(location=3) in vec4 aR; layout(location=4) in vec2 aW;
uniform mat4 uP; uniform vec2 uE; out vec4 vR; out vec4 vK; out float vL;
void main(){ vec4 a=uP*vec4(aA,1.),b=uP*vec4(aB,1.); float n=.6;
  if(a.w<n&&b.w<n){ gl_Position=vec4(2,2,2,1); return; }
  if(a.w<n) a=mix(a,b,(n-a.w)/(b.w-a.w)); if(b.w<n) b=mix(b,a,(n-b.w)/(a.w-b.w));
  vec2 pa=a.xy/a.w*uE*.5,pb=b.xy/b.w*uE*.5,d=pb-pa; float l=max(length(d),1e-4); d/=l; vec2 q=vec2(-d.y,d.x); float r=aW.x*.5+aW.y+1.;
  vec2 p=mix(pa,pb,aK.x)+q*aK.y*r+d*(aK.x*2.-1.)*r; vR=aR; vK=vec4(aK.y*r,aW,mix(-r,l+r,aK.x)); vL=l; gl_Position=vec4(p/uE*2.,0.,1.); }`;
export const CIZGI_F = `${BAS}
in vec4 vR; in vec4 vK; in float vL; out vec4 c;
void main(){ float d=length(vec2(vK.x,max(0.,max(-vK.w,vK.w-vL)))); float a=1.-smoothstep(vK.y*.5-.5,vK.y*.5+.7,d); float h=vK.z>0.?exp(-pow(d/(vK.z*.42+.5),2.))*.34:0.; c=vec4(vR.rgb*vR.a*(a+h),vR.a*a*.85); }`;

const TAM_V = `${BAS} out vec2 u; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); u=p; gl_Position=vec4(p*2.-1.,0,1); }`;
export { TAM_V };

export const ESIK_F = `${BAS} in vec2 u; out vec4 c; uniform sampler2D t; uniform vec2 px;
void main(){ vec4 s=vec4(0); for(int i=0;i<4;i++){ vec2 o=vec2(i&1,i>>1)*2.-1.; vec4 k=min(texture(t,u+o*px*.5),vec4(6.)); s+=k*.25; }
  float l=max(s.r,max(s.g,s.b)); float e=smoothstep(.72,1.5,l); c=vec4(s.rgb*e,s.a); }`;
export const KUCULT_F = `${BAS} in vec2 u; out vec4 c; uniform sampler2D t; uniform vec2 px;
void main(){ vec4 s=texture(t,u)*4.; s+=texture(t,u+px*vec2(-1,-1)); s+=texture(t,u+px*vec2(1,-1)); s+=texture(t,u+px*vec2(-1,1)); s+=texture(t,u+px*vec2(1,1)); c=s/8.; }`;
export const BUYUT_F = `${BAS} in vec2 u; out vec4 c; uniform sampler2D t; uniform vec2 px; uniform float k;
void main(){ vec4 s=texture(t,u+px*vec2(-2,0))+texture(t,u+px*vec2(2,0))+texture(t,u+px*vec2(0,2))+texture(t,u+px*vec2(0,-2));
  s+=2.*(texture(t,u+px*vec2(-1,1))+texture(t,u+px*vec2(1,1))+texture(t,u+px*vec2(-1,-1))+texture(t,u+px*vec2(1,-1))); c=s/12.*k; }`;

// Son birleştirme: karartılmış kamera + çizim + parlama
export const SON_F = `${BAS}
in vec2 u; out vec4 c; uniform sampler2D tV,tO,tB; uniform float uVar,uKarar,uZ,uParla,uFlas; uniform vec2 uE; uniform vec4 uYer; uniform float uAyna;
${GURULTU}
void main(){
  vec2 q=u-.5; float en=uE.x/uE.y; vec2 m=q*vec2(en,1.);
  vec3 bos=mix(vec3(.045,.052,.070),vec3(.012,.013,.019),smoothstep(.05,.95,length(m-vec2(0,.05)))); bos+=vec3(.012,.018,.032)*smoothstep(.55,.0,abs(q.y+.34))*smoothstep(1.,.1,abs(m.x));
  vec3 v=bos;
  if(uVar>.001){ vec2 k=q*uYer.xy+.5; k.x=uAyna>0.?1.-k.x:k.x; k.y=1.-k.y; vec3 s=texture(tV,k).rgb; float l=dot(s,vec3(.3,.59,.11)); s=mix(vec3(l),s,.68); s=pow(s,vec3(1.12))*vec3(.94,.97,1.03); s*=uKarar*mix(1.,.62,smoothstep(.35,1.05,length(m*vec2(.82,1.)))); v=mix(bos,s,uVar); }
  vec4 o=texture(tO,u),b=texture(tB,u);
  v*=1.-.42*clamp(b.a*1.5,0.,1.);
  vec3 r=v*(1.-clamp(o.a,0.,1.))+o.rgb+b.rgb*uParla;
  float l=max(r.r,max(r.g,r.b)); r=mix(r,vec3(1.)-exp(-r*1.35),smoothstep(.55,1.6,l)); r+=uFlas*vec3(.75,.85,1.);
  r+=(kar3(vec3(gl_FragCoord.xy,fract(uZ)*61.))-.5)*(1.6/255.); c=vec4(clamp(r,0.,1.),1.); }`;
