/* GLSL. Ortak ışık: gökyüzü bir kez ışın yürüterek dokuya pişirilir; su, köpük, sörfçü ve sis hep onu okur. */
const GL = {};
GL.common = `
precision highp float; precision highp sampler2D;
uniform highp sampler2D uSky; uniform sampler2D uNt, uFt;
uniform vec3 uSun, uSunCol, uCam, uDeep, uScat;
uniform float uTime, uH, uPeel, uFlow, uFogD, uMist;
#define PI 3.14159265
float sat(float x){return clamp(x,0.,1.);}
vec2 skyUV(vec3 d){return vec2(atan(d.z,d.x)/(2.*PI)+.5, sqrt(clamp(d.y,.0004,1.)));}
vec3 sky(vec3 d,float lod){return textureLod(uSky,skyUV(d),lod).rgb;}
vec3 fogIt(vec3 c,vec3 p){
  vec3 v=p-uCam; float d=length(v); v/=d; float f=1.-exp(-d*uFogD);
  vec3 h=sky(normalize(vec3(v.x,.03+max(v.y,0.)*.4,v.z)),4.);
  h+=uSunCol*.05*pow(sat(dot(v,uSun)),6.);
  return mix(c,h,f);
}`;

GL.quad = `varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,1.,1.);}`;

/* döşenebilir su eğimleri: yönlü dalga spektrumu. rg = eğim, b = yükseklik */
GL.waves = `precision highp float; varying vec2 vUv;
float h1(float n){return fract(sin(n*127.1)*43758.5453);}
void main(){ vec2 g=vec2(0.); float h=0.;
  for(int i=0;i<64;i++){ float f=float(i);
    float k=floor(2.+pow(f/63.,1.7)*44.), a=(h1(f+.3)-.5)*3.6+.5;
    vec2 q=floor(k*vec2(cos(a),sin(a))+.5); float l=max(length(q),1.);
    float amp=.55*pow(l,-1.25), ph=dot(q,vUv)*6.2831853+h1(f+9.7)*6.2831853;
    float s=sin(ph),e=exp(s-1.); h+=amp*e; g+=amp*e*cos(ph)*q*6.2831853*.1; }
  gl_FragColor=vec4(g*.35+.5,h*.6,1.); }`;

/* döşenebilir köpük: r = kabarcık ağı, g = bulutsu gürültü, b = ince kabarcık, a = akış çizgileri */
GL.foam = `precision highp float; varying vec2 vUv;
vec2 h2(vec2 p){return fract(sin(vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3))))*43758.5453);}
float vn(vec2 p,float w){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  #define H(o) h2(mod(i+o,w)).x
  return mix(mix(H(vec2(0,0)),H(vec2(1,0)),f.x),mix(H(vec2(0,1)),H(vec2(1,1)),f.x),f.y);}
float fbm(vec2 p,float w){float s=0.,a=.5;for(int i=0;i<6;i++){s+=a*vn(p*w,w);w*=2.;a*=.5;p+=.137;}return s;}
vec2 wor(vec2 p,float w){p*=w;vec2 i=floor(p),f=fract(p);float a=9.,b=9.;
  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=vec2(x,y),r=o+h2(mod(i+o,w))-f;float d=dot(r,r);if(d<a){b=a;a=d;}else if(d<b)b=d;}
  return sqrt(vec2(a,b));}
void main(){ vec2 p=vUv; vec2 q=p+.05*(vec2(fbm(p,5.),fbm(p+.5,5.))-.5);
  float n=fbm(p,4.);
  vec2 a=wor(q,9.),b=wor(q+.31,21.),c=wor(q+.7,52.);
  float web=max(1.-smoothstep(.0,.34,a.y-a.x),.8*(1.-smoothstep(0.,.36,b.y-b.x)));
  web=max(web*(.45+n),.55*(1.-smoothstep(0.,.4,c.y-c.x))*n*1.5);
  float fine=1.-wor(p,96.).x*.9; fine=mix(fine,1.-wor(p+.2,44.).x,.4);
  float st=0.;{float w=26.,s=.5;for(int i=0;i<4;i++){float v=vn(vec2(p.x*w,p.y*4.),0.+w);st+=s*(1.-abs(2.*v-1.));w*=2.;s*=.55;}}
  gl_FragColor=vec4(web,n,fine,st); }`;

/* gökyüzü: saçılma yaklaşımı + hacimsel kümülüs + sirüs */
GL.skyBake = `precision highp float; varying vec2 vUv;
uniform vec3 uSun,uSunCol,uZen,uHor,uCloudA,uCloudB; uniform float uCover,uCirrus,uSteps;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p,int o){float s=0.,a=.5;for(int i=0;i<6;i++){if(i>=o)break;s+=a*n3(p);p=p*2.03+7.1;a*=.5;}return s;}
float dens(vec3 p,int o){float h=(p.y-1.)/1.5;if(h<0.||h>1.)return 0.;
 float c=fb(p*vec3(.42,.5,.42)+3.,o)+.28*(fb(p*.11+11.,3)-.5);
 return clamp((c-(1.-uCover)-.22*h*h)*3.6,0.,1.)*smoothstep(0.,.12,h);}
void main(){ float az=(vUv.x-.5)*6.2831853,y=vUv.y*vUv.y,c=sqrt(max(0.,1.-y*y)); vec3 d=vec3(cos(az)*c,y,sin(az)*c);
 float s=max(dot(d,uSun),0.);
 vec3 col=mix(uHor,uZen,pow(y,.42)); col+=uSunCol*(.022*pow(s,3.)+.07*pow(s,18.)+.3*pow(s,180.));
 float haze=exp(-y*9.); col=mix(col,uHor*(1.+.25*pow(s,4.)),haze*.55);
 { vec2 q=d.xz/(d.y+.12); float ci=fb(vec3(q*vec2(.9,2.6),3.)+fb(vec3(q*1.7,1.),4),6); ci=smoothstep(.62,1.05,ci)*uCirrus*smoothstep(.02,.3,y);
   col=mix(col,uSunCol*.24+uHor*.5,ci); }
 float T=1.; vec3 L=vec3(0.);
 float t0=1./max(d.y+.035,.02),t1=2.5/max(d.y+.035,.02); t1=min(t1,t0+9.);
 if(t0<34.){ float dt=(t1-t0)/uSteps,t=t0+dt*h3(vec3(gl_FragCoord.xy,1.));
  float ph=.35+1.3*pow(s,10.)+.5*pow(s,3.);
  for(int i=0;i<64;i++){ if(float(i)>=uSteps||T<.02)break; vec3 p=d*t; p.y+=.035*t; float D=dens(p,6);
   if(D>.01){ float l=0.; for(int k=1;k<=4;k++) l+=dens(p+uSun*float(k)*.16,4);
     float sh=exp(-l*1.25)*(1.-.6*exp(-D*5.)); float hh=clamp((p.y-1.)/1.5,0.,1.);
     vec3 e=uSunCol*sh*ph*.62+mix(uCloudB,uCloudA,hh)*.9; float a=1.-exp(-D*dt*4.5); L+=T*a*e; T*=1.-a; }
   t+=dt; }
  float f=exp(-t0*.055); L=mix(col*(1.-T),L,f); }
 gl_FragColor=vec4(col*T+L,1.); }`;

GL.bg = GL.common + `varying vec2 vUv; uniform mat4 uInvVP;
void main(){ vec4 a=uInvVP*vec4(vUv*2.-1.,1.,1.); vec3 d=normalize(a.xyz/a.w-uCam);
 vec3 c=sky(d,0.); float s=dot(d,uSun); c+=uSunCol*(smoothstep(.99990,.99996,s)*30.+.35*pow(max(s,0.),900.));
 gl_FragColor=vec4(c,1.); }`;

/* ---- su ---- */
GL.waterVS = GL.common + `
uniform highp sampler2D uA,uB,uC; uniform float uSC,uChop,uSMIN,uSMAX;
varying vec3 vP,vN; varying vec4 vK; varying vec4 vL; varying vec3 vW;
const float NU=${Wave.NU}.,NS=${Wave.NS}.;
vec4 rd(highp sampler2D t,int i,float v){int j=int(floor(v));float f=v-float(j);return mix(texelFetch(t,ivec2(i,j),0),texelFetch(t,ivec2(i,j+1),0),f);}
void main(){
  float r=position.y, ar=abs(r), sg=sign(r);
  float s=uSC*uH+sg*(1.5*ar+8.5*pow(ar,4.))*uH; float fr=max(0.,ar-.93)/.07; s+=sg*fr*fr*6000.;
  float idx=position.x; int i=int(clamp(idx,0.,NU-1.));
  float wx=s+uPeel, lip=(i>${Wave.FACE1}&&i<=${Wave.CREST})?1.-abs(float(i)-${Wave.TIP}.)/(i<=${Wave.TIP}?${Wave.TIP - Wave.FACE1}.:${Wave.CREST - Wave.TIP}.):0.;
  float nz=textureLod(uFt,vec2(wx/(uH*2.1),uTime*.03),2.).g-.45, nz2=textureLod(uFt,vec2(wx/(uH*.55),uTime*.05+.4),1.).g-.45;
  float q=s/uH+lip*(nz*.7+nz2*.35);
  float v=clamp((q-uSMIN)/(uSMAX-uSMIN)*(NS-1.),0.,NS-1.001);
  vec4 A=rd(uA,i,v); vec3 N=normalize(rd(uB,i,v).xyz+vec3(0.,1e-5,0.)); vec4 C=rd(uC,i,v);
  float top=rd(uA,${Wave.CREST},v).y;
  vec3 P=vec3(s,A.y*uH,A.x*uH); float arc=A.z*uH;
  if(idx<0.){float k=-idx/14.;float e=k*k*k*7000.;P.z+=e;arc-=e;}
  if(idx>NU-1.){float k=(idx-NU+1.)/14.;float e=k*k*k*7000.;P.z-=e;arc+=e;}
  float m=arc-uFlow, far=1./(1.+length(P-uCam)*.004);
  // kırılmış suyun kaynaması
  float geo=A.w*A.w*(1.-.75*lip)*step(0.,idx)*step(idx,NU-1.);
  vec2 bw=vec2(wx,arc-uFlow*.35)/uH;
  float b1=textureLod(uFt,bw*.55+vec2(0.,uTime*.02),2.).g, b2=textureLod(uFt,bw*1.7+vec2(uTime*.03,0.),1.).g;
  float bump=(b1-.42)*.36+(b2-.45)*.14;
  P+=N*geo*bump*uH*.62;
  float ch=sin(.31*wx+.17*m)+.7*sin(.23*wx-.41*m+1.3)+.5*sin(.67*wx+.53*m+4.1)+.35*sin(1.07*m-.45*wx+2.2);
  P+=N*ch*uChop*(1.-lip)*far;
  // uzak açık denizde süren ölü dalga
  P.y+=uH*.05*sin(P.z*.021/uH*20.+wx*.004)*smoothstep(4.,9.,abs(P.z)/uH);
  vP=P; vN=N; vW=vec3(wx,m,q); vK=vec4(A.w,lip,geo,top*uH); vL=vec4(C.xyz,A.y);
  gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`;
GL.waterFS = GL.common + `
varying vec3 vP,vN; varying vec4 vK; varying vec4 vL; varying vec3 vW;
uniform vec3 uSurf,uSurfN,uSurfD; uniform float uRough,uLb,uOverc;
void main(){
  vec3 N=normalize(vN),V=uCam-vP; float dist=length(V); V/=dist;
  float foam=vK.x, lip=vK.y, geo=vK.z, sig=vW.z, face=sat(1.-N.y);
  vec2 w=vW.xy;
  vec4 f1=texture2D(uFt,w/vec2(8.3,11.)), f2=texture2D(uFt,w/2.6+.37), f3=texture2D(uFt,w/95.+vec2(uTime*.002,0.));
  vec4 st=texture2D(uFt,vec2(w.x/17.,w.y/64.));
  // dudak ucunda su tabakası damlalara ayrılır
  float edge=smoothstep(.55,1.,lip)*smoothstep(.1,.35,-sig/uLb)*(1.-smoothstep(uLb+.9,uLb+1.8,-sig));
  if(edge*1.18>.36+.5*f1.g+.42*f2.b) discard;
  // küçük dalga eğimleri; yüzde su cam gibi gerilir
  vec2 an=vec2(1.,mix(1.,.42,face)); float lod=dist/(dist+90.);
  vec2 s1=texture2D(uNt,w*an/37.).xy-.5, s2=texture2D(uNt,(mat2(.8,.6,-.6,.8)*w)*an/11.+vec2(uTime*.012,0.)).xy-.5, s3=texture2D(uNt,(mat2(.6,-.8,.8,.6)*w)*an/2.9-vec2(0.,uTime*.03)).xy-.5;
  float gl=mix(1.,.5,smoothstep(.2,.8,face));
  vec2 sl=(s1*.62+s2*.6*(1.-lod*.4)+s3*.42*(1.-lod))*uRough*gl;
  vec3 Tx=normalize(vec3(1.,0.,0.)-N*N.x), Tm=cross(N,Tx); if(dot(Tm,vec3(0.,1.,-1.))<0.)Tm=-Tm;
  if(geo>.02){ vec2 bw=vec2(w.x,w.y+uFlow*.65)/uH; vec2 e=vec2(.02,0.);
    #define BH(p) (texture2D(uFt,(p)*.55+vec2(0.,uTime*.02)).g*.36+texture2D(uFt,(p)*1.7+vec2(uTime*.03,0.)).g*.22+texture2D(uFt,(p)*5.1).g*.07)
    float h0=BH(bw); sl+=geo*1.0*vec2(BH(bw+e.xy)-h0,BH(bw+e.yx)-h0)/e.x*.9; }
  vec3 n=normalize(N-Tx*sl.x-Tm*sl.y);
  float NV=max(dot(n,V),.0), F=.02+.98*pow(1.-NV,5.); F*=mix(1.,.72,lod);
  float open=exp(-max(-sig-.15,0.)*.85);                       // tüpün ağzından giren ışık
  float cov=smoothstep(.15,.7,-sig/uLb)*step(vL.w,1.)*(1.-smoothstep(.15,.6,vL.y));
  float amb=mix(vL.y,1.,.18)+ (1.-vL.y)*.42*open;
  // yansıma: gökyüzü, dalganın kendisi ya da tüpün içi
  vec3 R=reflect(-V,n); float below=step(R.y,0.); R.y=abs(R.y)+.01;
  vec3 Rs=sky(normalize(R),1.2+3.2*lod);
  float el=R.y/max(-R.z,.001), wel=max(vK.w-vP.y,0.)/max(vP.z+.1*uH,.05*uH);
  float hit=step(R.z,0.)*(1.-smoothstep(wel*.75,wel*1.15,el))*step(-uH*.1,vP.z);
  float hy=sat(el/max(wel,.01));
  vec3 thick=vec3(8.5,3.3,2.7);
  vec3 wave=uDeep*1.1+uScat*(.05+.4*hy*hy*hy)*(.35+.25*uSunCol);
  vec3 refl=mix(Rs,wave,max(hit*.9,0.));
  float mouth=smoothstep(.35,.95,R.x)*open;
  refl=mix(refl,mix(wave*.55,Rs,mouth),cov);
  // suyun gövdesi: soğurma + ince yerlerden geçen güneş
  vec3 skyA=sky(vec3(0.,.8,.3),8.)*1.15;
  float bk=max(dot(-V,uSun),0.), ph=.42+1.1*pow(bk,4.)+.25*bk;
  vec3 tr=exp(-(vL.z+.02)*thick)*(1.-vL.x*.75);
  vec3 body=uDeep*(skyA*amb*.9+uSunCol*vL.x*.14)+uScat*(skyA*amb*.10+uSunCol*vL.x*.05*max(dot(N,uSun),0.));
  body+=uScat*tr*(uSunCol*ph*.85+skyA*.55);
  body+=uScat*uSunCol*.05*pow(sat(vL.w),2.)*face;              // tepeye doğru açılan renk
  vec3 col=mix(body,refl,F);
  // güneş parıltısı
  vec3 Hh=normalize(V+uSun); float a=mix(.0012,.02,lod)+.004; float nh=max(dot(n,Hh),0.), D=a/(PI*pow(nh*nh*(a-1.)+1.,2.));
  col+=uSunCol*min(D*.05*(.02+.98*pow(1.-max(dot(V,Hh),0.),5.))/max(NV,.18),14.)*vL.x*(1.-uOverc)*max(dot(N,uSun)+.1,0.);
  // köpük
  float near=(1.-smoothstep(-.5,2.6,sig));
  vec4 st2=texture2D(uFt,vec2(w.x/7.3+f3.g*.25,w.y/38.)); float streak=smoothstep(.45,1.,st.a*.55+st2.a*.5)*(.35+.65*near)*smoothstep(.08,.5,face)*sat(1.15-vL.w*.4)*mix(.55,1.,smoothstep(8.,45.,dist))*(.45+.75*f2.b);
  float patch_=smoothstep(.44,.72,f3.g)*(1.-smoothstep(.25,.8,face))*step(vP.z,7000.);
  float cover=max(foam*1.22,max(streak*.62*(.45+near),patch_*(.34+.3*near)));
  cover=max(cover,smoothstep(.1,.9,lip)*.55*smoothstep(0.,.3,-sig));
  float wd=length(vP-uSurf); 
  vec2 wq=w+vec2(f2.g-.5,f1.g-.5)*1.6; float w2=texture2D(uFt,wq/vec2(5.1,7.7)+.6).r; float tx=(f1.r*.3+w2*.34)*(.45+1.1*f2.g)+f2.r*.16+f2.b*.2*(.4+f1.g); tx=mix(tx,.35+.4*f1.g+.3*f2.b,geo*.8); vec4 lf=texture2D(uFt,vec2(w.x/6.5+f3.g*.6,w.y/31.)); tx=mix(tx,lf.a*.5+lf.g*.3+f2.g*.34,smoothstep(0.,.25,lip)*.85);
  tx=mix(tx,st2.a*.55+f2.b*.3+f1.g*.2,smoothstep(.1,.5,face)*(1.-foam)*(1.-step(.001,lip))); float fo=smoothstep(1.-cover,1.-cover+.5,tx)*sat(cover*3.); fo=max(fo,smoothstep(.75,1.,foam)*.93);
  if(fo>.004){
    vec3 fn=normalize(n+N*.35); float nl=sat(dot(fn,uSun)*.8+.2), ao=mix(1.,.42+.95*f1.g*(.55+.6*f2.g)+.1,sat(geo*1.2+.35));
    vec3 fa=mix(sky(normalize(vec3(fn.x,max(fn.y,.12),fn.z)),6.),skyA,.4);
    vec3 su=mix(uSunCol,vec3(dot(uSunCol,vec3(.3,.5,.2))),.6); fa=mix(fa,vec3(dot(fa,vec3(.3,.5,.2)))*vec3(.94,1.,1.06),.6); vec3 fc=vec3(.90,.94,.95)*(su*(vL.x*nl*.62+.16*tr+.05*ph*(1.-vL.x))+fa*amb*1.35)*ao;
    fc=mix(fc,fc*(uScat*1.4+.35),.28*(1.-fo)+.18*(1.-ao));
    col=mix(col,fc,fo*mix(.82,1.,foam));
  }
  // sörfçünün teması ve gölgesi
  vec3 dq=vP-uSurf; dq-=uSurfN*dot(dq,uSurfN); float al=dot(dq,uSurfD); dq-=uSurfD*al; float sd=length(vec2(max(abs(al)-1.,0.),length(dq)));
  col*=1.-.6*exp(-sd*sd*5.);
  gl_FragColor=vec4(fogIt(col,vP),1.);
}`;

/* ---- püskürme ---- */
GL.partVS = GL.common + `attribute vec4 aP,aQ; attribute vec3 aV; varying vec2 vU; varying vec4 vQ; varying vec3 vP; varying float vSt;
void main(){ vec4 c=viewMatrix*vec4(aP.xyz,1.); vec3 vv=(viewMatrix*vec4(aV,0.)).xyz; vec2 p=position.xy; vU=p; vQ=aQ; vP=aP.xyz;
  float st=step(1.5,aQ.z); vSt=st; float sz=aP.w;
  if(st>.5){ vec2 d=vv.xy; float l=length(d)+1e-4; d/=l; p=d*p.x*(1.+min(l*.045,2.2))+vec2(-d.y,d.x)*p.y; }
  else { float a=aQ.y*6.283+uTime*(aQ.y-.5)*.5; p=mat2(cos(a),sin(a),-sin(a),cos(a))*p; }
  c.xy+=p*sz; gl_Position=projectionMatrix*c; { vec4 q=projectionMatrix*vec4(0.,0.,min(c.z+sz*2.4,-.2),1.); gl_Position.z=q.z/q.w*gl_Position.w; }   // derinliği öne al: puf suya düz çizgiyle kesilmesin
  vQ.w=smoothstep(.3+sz*.5,1.2+sz*1.6,-c.z); }`;
GL.partFS = GL.common + `varying vec2 vU; varying vec4 vQ; varying vec3 vP; varying float vSt; uniform float uShade;
void main(){ float r=length(vU); if(r>1.)discard; vec4 t=texture2D(uFt,vU*.33+vQ.y*vec2(7.13,3.71)); vec4 t2=texture2D(uFt,vU*.21+vQ.y*vec2(1.7,9.1));
  float a; if(vSt>.5) a=(1.-smoothstep(.2,1.,r))*smoothstep(.42,.75,t2.b*(1.2-r*.5)); 
  else { a=(1.-smoothstep(.0,.95,r+(t.g-.42)*2.4))*(.45+t2.g*.9); if(vQ.z>.5) a*=smoothstep(.42,.85,t2.b*.7+t.g*.5+.12*(1.-r))*1.3; }
  a*=vQ.x*vQ.w*(1.-smoothstep(.62,1.,r)); if(a<.004)discard;
  vec3 V=normalize(uCam-vP); float bk=max(dot(-V,uSun),0.); vec3 sk=sky(vec3(0.,.75,.3),7.);
  float li=.5+.5*(vU.y*.7+(t.g-.45)*1.2);
  vec3 su=mix(uSunCol,vec3(dot(uSunCol,vec3(.3,.5,.2))),.45); vec3 c=vec3(.93,.96,.97)*(su*(.15+.22*li+.5*pow(bk,5.))+sk*(.62+.35*li))*uShade;
  c=fogIt(c,vP); gl_FragColor=vec4(c*a,a); }`;

/* ---- sörfçü, tahta, jet ski, kıyı ---- */
GL.objVS = GL.common + `varying vec3 vP,vN,vR;
#ifdef SKIN
attribute vec4 aJ,aW; uniform mat4 uB[15];
#endif
void main(){ vec3 p=position,n=normal; vR=position;
#ifdef SKIN
  mat4 m=uB[int(aJ.x)]*aW.x+uB[int(aJ.y)]*aW.y+uB[int(aJ.z)]*aW.z+uB[int(aJ.w)]*aW.w; p=(m*vec4(p,1.)).xyz; n=mat3(m)*n;
#endif
  vec4 w=modelMatrix*vec4(p,1.); vP=w.xyz; vN=mat3(modelMatrix)*n; gl_Position=projectionMatrix*viewMatrix*w; }`;
GL.objFS = GL.common + `varying vec3 vP,vN,vR; uniform float uShade,uSnow; uniform vec3 uRock,uGreen;
void main(){ vec3 N=normalize(vN),V=normalize(uCam-vP); if(!gl_FrontFacing)N=-N; vec3 al=vec3(.5); float gloss=.35,rough=.12; vec3 r=vR; float ax=abs(r.x);
#if KIND==0
  al=vec3(.018,.022,.027);                                                         // neopren
  float seam=0.*step(1.3,r.y);
  if(ax>.27&&ax<.62) al=mix(al,vec3(.03,.2,.24),smoothstep(1.40,1.435,r.y)*.9);
  if(r.y<.86&&r.y>.12) al=mix(al,vec3(.03,.2,.24),smoothstep(.02,.05,(r.x>0.?r.x-.11-(.92-r.y)*.09:-r.x-.11-(.92-r.y)*.09))*.9);
  if(ax<.205&&r.y>.985&&r.y<1.475){ al=vec3(.78,.085,.03); gloss=.2;                 // darbe yeleği
    al*=.62+.38*smoothstep(.0,.014,abs(fract(r.y*10.5)-.5)*.095); if(ax<.006&&r.z>0.)al=vec3(.05); if(abs(r.y-1.16)<.014)al=vec3(.03); if(r.z<0.&&abs(r.y-1.33)<.035&&ax<.11)al=vec3(.85);}
  if(ax>.755||r.y<.062||(r.y>1.485)){ al=vec3(.50,.27,.17); gloss=.25; }
  if(r.y>1.56){ float hair=smoothstep(-.005,.02,-(r.z-.028)+max(0.,r.y-1.725)*1.6)*smoothstep(1.60,1.645,r.y-r.z*.4); al=mix(al,vec3(.05,.03,.018),hair);
    if(r.z>.06){ float ey=length(vec2(abs(ax-.031)*.8,r.y-1.672)); al=mix(vec3(.04,.025,.02),al,smoothstep(.007,.012,ey)); al=mix(vec3(.1,.055,.035),al,smoothstep(.003,.007,abs(r.y-1.69-.1*(.031-abs(ax-.031)))+step(.05,ax)+step(ax,.012))); al=mix(al,vec3(.4,.14,.11),(1.-smoothstep(.003,.008,abs(r.y-1.612)))*step(ax,.024)); } }
#elif KIND==1
  al=vec3(.82,.83,.80); gloss=.6; float top=step(0.,r.y);
  if(abs(r.z)<.004)al=vec3(.25,.16,.09);
  float d=r.x-abs(r.z)*.9; if(d>.62&&d<.86)al=vec3(.80,.10,.03); if(d>.90&&d<.94)al=vec3(.02,.16,.2); if(r.x<-1.02)al=vec3(.02,.16,.2);
  if(top>.5&&r.x<-.18&&r.x>-.62&&abs(r.z)<.15){al=vec3(.06);gloss=.15;}
  if(top>.5&&r.x>.18&&r.x<.5&&abs(r.z)<.14){al=vec3(.06);gloss=.15;}
#elif KIND==2
  al=vec3(.8,.82,.82); if(r.y>.62)al=vec3(.03); if(r.y<.32)al=vec3(.72,.09,.03); if(r.y>.9)al=vec3(.05,.07,.08); gloss=.6;
#else
  float sl=N.y; vec4 tt=texture2D(uFt,r.xz/310.), t2=texture2D(uFt,vec2(r.x+r.z,r.y*1.8)/130.);
  al=mix(uRock*(.55+.9*t2.g),uGreen*(.5+tt.g),smoothstep(.52,.8,sl+tt.g*.25-.1)); al=mix(vec3(.85),al,smoothstep(1.,9.,r.y-6.*tt.g)); gloss=0.;
#endif
  float sh=uShade, nl=max(dot(N,uSun),0.);
#if KIND==3
  sh=1.;
#endif
  vec3 am=mix(uScat*.22+uDeep,sky(normalize(vec3(N.x,abs(N.y)+.05,N.z)),7.),sat(N.y*.5+.55))*mix(.45,1.,sh);
  vec3 c=al*(uSunCol*nl*.9*sh+am*1.05);
  vec3 Hh=normalize(V+uSun); float F=.04+.96*pow(1.-max(dot(N,V),0.),5.);
  c+=gloss*(uSunCol*pow(max(dot(N,Hh),0.),90.)*1.6*sh*step(0.,dot(N,uSun))+sky(reflect(-V,N),4.)*F*mix(.4,1.,sh));
  c+=uSunCol*.10*pow(1.-max(dot(N,V),0.),3.)*pow(max(dot(-V,uSun),0.),2.)*sh;
  gl_FragColor=vec4(fogIt(c,vP),1.); }`;

/* tahtanın izi */
GL.wakeVS = GL.common + `attribute vec3 aT; varying vec3 vT,vP; void main(){vT=aT;vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`;
GL.wakeFS = GL.common + `varying vec3 vT,vP; uniform float uShade; void main(){ float e=abs(vT.x); vec4 t=texture2D(uFt,vec2(vT.x*.16+.3,vT.z*.11)),t2=texture2D(uFt,vec2(vT.x*.5,vT.z*.42));
  float a=(1.-smoothstep(.45,1.,e))*vT.y*.9*smoothstep(1.5,6.,length(vP-uCam)); float k=t.r*.5+t2.b*.5+.3*smoothstep(.3,.8,e)*(1.-smoothstep(.8,1.,e)); a*=smoothstep(.9-vT.y*.55,1.2-vT.y*.5,k+.1);
  vec3 k7=sky(vec3(0.,.8,.3),7.); vec3 c=vec3(.92,.96,.97)*(vec3(dot(uSunCol,vec3(.3,.5,.2)))*.24*uShade+mix(k7,vec3(dot(k7,vec3(.3,.5,.2))),.5)*(.5+.6*uShade)); gl_FragColor=vec4(fogIt(c,vP)*a,a);}`;

/* ---- son işlem ---- */
GL.down = `precision highp float; varying vec2 vUv; uniform sampler2D tA; uniform vec2 uPx; uniform float uFirst;
vec3 g(vec2 o){vec3 c=texture2D(tA,vUv+o*uPx).rgb; c=min(c,vec3(30.)); if(uFirst>.5){float l=max(c.r,max(c.g,c.b)); c*=smoothstep(.95,2.6,l);} return c;}
void main(){ vec3 c=g(vec2(0.))*.25; c+=(g(vec2(1,1))+g(vec2(-1,1))+g(vec2(1,-1))+g(vec2(-1,-1)))*.125; c+=(g(vec2(2,0))+g(vec2(-2,0))+g(vec2(0,2))+g(vec2(0,-2)))*.0625; gl_FragColor=vec4(c,1.);}`;
GL.up = `precision highp float; varying vec2 vUv; uniform sampler2D tA,tB; uniform vec2 uPx;
void main(){ vec3 c=vec3(0.); for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){float w=(x==0?2.:1.)*(y==0?2.:1.);c+=texture2D(tA,vUv+vec2(x,y)*uPx).rgb*w/16.;} gl_FragColor=vec4(c*.85+texture2D(tB,vUv).rgb,1.);}`;
GL.final = `precision highp float; varying vec2 vUv; uniform sampler2D tA,tB,uFt; uniform vec2 uSunS,uRes; uniform float uTime,uWet,uUnder,uSpeed,uRay,uExp,uFlash,uSatu; uniform vec3 uTint,uScat;
float h1(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.54);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec3 drops(vec2 uv,float n,float amt){ vec2 g=uv*vec2(uRes.x/uRes.y,1.)*n; g.y+=uTime*.12*(1.+h1(floor(g.xx))); vec2 i=floor(g),f=fract(g)-.5; float r=h1(i+n); if(r>amt)return vec3(0.);
  vec2 c=(vec2(h1(i+3.1),h1(i+7.7))-.5)*.5; float R=.12+.26*h1(i+1.7); vec2 d=f-c; d.y*=.8; d+=.05*(texture2D(uFt,uv*2.+r).gb-.5); float l=length(d); return vec3(d*(1.-smoothstep(R*.2,R,l)),(1.-smoothstep(R*.7,R,l))); }
void main(){ vec2 uv=vUv,c=uv-.5; vec3 dr=vec3(0.);
  if(uWet>.01){ dr=drops(uv,6.,uWet*.22)+drops(uv+.37,13.,uWet*.3)+drops(uv+.11,29.,uWet*.3); uv-=dr.xy*vec2(.3,.4); }
  if(uUnder>.01) uv+=uUnder*.012*vec2(sin(uv.y*17.+uTime*2.3),cos(uv.x*14.+uTime*1.9));
  vec3 col=texture2D(tA,uv).rgb;
  float sp=uSpeed*dot(c,c)*1.5; if(sp>.02){ vec3 s=col; for(int i=1;i<6;i++) s+=texture2D(tA,uv-c*sp*.055*float(i)).rgb; col=s/6.; }
  vec3 bl=texture2D(tB,uv).rgb; col+=bl*.11;
  if(uRay>.01){ vec2 d=(uSunS-uv)/30.; vec2 p=uv+d*.6*h1(vUv*uRes); vec3 s=vec3(0.); float w=1.; for(int i=0;i<30;i++){ s+=min(texture2D(tB,p).rgb,vec3(2.5))*w; w*=.955; p+=d; } col+=s*.0085*uRay; }
  col+=dr.z*bl*.12; col*=1.-.25*smoothstep(.2,.9,length(dr.xy)*6.);
  if(uUnder>.01){ float y=uv.y; float ra=texture2D(uFt,vec2((c.x)/(1.35-y)*.35+uTime*.012,uTime*.02)).g; vec3 u=mix(uScat*.03,uScat*.42,pow(y,1.8)); u+=uScat*pow(ra,3.)*1.5*y*y;
    float b=0.; for(int i=0;i<3;i++){float k=5.+float(i)*6.; vec2 q=vUv*vec2(uRes.x/uRes.y,1.)*k; q.y-=uTime*(1.1+float(i)*.5); vec2 id=floor(q); vec2 f=fract(q)-.5-(vec2(h1(id),h1(id+4.))-.5)*.6; float R=.015+.05*h1(id+9.)*h1(id+6.)*2.,l=length(f); b+=step(.62,h1(id+2.))*((1.-smoothstep(R*.9,R,l))*.25+(1.-smoothstep(0.,R*.25,abs(l-R*.85)))*.6);}
    float fo=texture2D(uFt,vUv*1.3+vec2(uTime*.13,-uTime*.2)).g*texture2D(uFt,vUv*2.7-vec2(uTime*.2,uTime*.1)).g; u+=vec3(.7,.9,.95)*smoothstep(.2,.42,fo)*uFlash; u+=b*uScat*.55; col=mix(col,u,uUnder); }
  col*=uExp*uTint; col=aces(col); float l=dot(col,vec3(.2126,.7152,.0722)); col=mix(vec3(l),col,uSatu);
  col=pow(col,vec3(1./2.2)); col*=1.-.42*pow(length(c)*1.2,2.6); col+=(h1(vUv*uRes+fract(uTime))-.5)*.018;
  gl_FragColor=vec4(col,1.); }`;
