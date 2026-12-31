// Çizim motoru (WebGL2). Kamera görüntüsünü çizer; pencerelerin içinde kemikleri
// saydam camlar gibi üst üste toplar: yüzey bakışa yandan geldikçe parlar, röntgendeki gibi.

import { EL_KEMIKLERI, ceneSayilari } from './iskelet.js';

const TAM_EKRAN = `#version 300 es
out vec2 u;
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); u=p; gl_Position=vec4(p*2.-1.,0.,1.); }`;

const GURULTU = `
float kar(ivec3 p){ uint h=uint(p.x)*374761393u+uint(p.y)*668265263u+uint(p.z)*2147483647u; h=(h^(h>>13))*1274126177u; return float((h^(h>>16))&65535u)/65535.; }
float gur(vec3 p){ ivec3 i=ivec3(floor(p)); vec3 f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(kar(i),kar(i+ivec3(1,0,0)),f.x),mix(kar(i+ivec3(0,1,0)),kar(i+ivec3(1,1,0)),f.x),f.y),
             mix(mix(kar(i+ivec3(0,0,1)),kar(i+ivec3(1,0,1)),f.x),mix(kar(i+ivec3(0,1,1)),kar(i+ivec3(1,1,1)),f.x),f.y),f.z); }`;

// Kafa: önce kişiye uydurulur, alt çene eklemi çevresinde döner, sonra kameraya izdüşer.
const KAFA_V = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec4 tur;
uniform mat3 R; uniform vec3 T; uniform vec2 odak; uniform vec4 yer;
uniform vec3 oturt[6]; uniform vec2 eksen; uniform vec4 cene; uniform mat3 boyun; uniform vec3 pivot;
out vec3 vn; out vec3 vp; out vec4 vt; out vec3 vr;
vec3 uydur(vec3 q){
  float f=oturt[0].y,e=oturt[0].z;
  for(int i=0;i<5;i++){ float t=clamp((q.y-oturt[i].x)/(oturt[i+1].x-oturt[i].x),0.,1.); if(t>0.){ f=mix(oturt[i].y,oturt[i+1].y,t); e=mix(oturt[i].z,oturt[i+1].z,t); } }
  return vec3(q.x*e,q.y+f,q.z);
}
void main(){
  vec3 q=uydur(p), m=n;
  if(tur.x>.5){ vec2 d=q.yz-eksen; q.yz=eksen+cene.zw+vec2(d.x*cene.x-d.y*cene.y,d.x*cene.y+d.y*cene.x); m.yz=vec2(n.y*cene.x-n.z*cene.y,n.y*cene.y+n.z*cene.x); }
  if(tur.z>0.){ q=mix(q,pivot+boyun*(q-pivot),tur.z); }
  vec3 k=R*q+T; vn=R*m; vp=k; vt=tur; vr=p;
  vec2 g=odak*k.xy/-k.z;               // görüntüde -1..1
  gl_Position=vec4(g*yer.xy+yer.zw,0.,1.);
}`;
const KAFA_F = `#version 300 es
precision highp float;
in vec3 vn; in vec3 vp; in vec4 vt; in vec3 vr; out vec4 o; uniform float guc; uniform vec3 T;
void main(){
  float c=dot(normalize(vn),normalize(vp)),f=1.-abs(c);
  // Dişin tacı mine yüzünden en parlak yerdir; kökü soluk kalır.
  float tac=1.-smoothstep(.75,1.25,abs(vr.y+4.5-(4.6-vr.z)*.2));
  float a=.034+.20*pow(f,1.7)+.95*pow(f,4.6);
  if(vt.y>.5) a=mix(.01+.03*f+.10*pow(f,3.),.30+.50*pow(f,1.2)+1.05*pow(f,2.6),tac);
  // Önde duran yüzeyler belirgin; başın arkası ve kemiklerin iç yüzleri geride kalır.
  float on=dot(vp-T,normalize(-T));
  float yuz=mix(1.,.5,smoothstep(-.12,.12,c));
  if(vt.z>0.) a*=.62*yuz;                                   // boyun omurları
  else if(vt.y>.5) a*=mix(.22,1.,smoothstep(-.5,3.6,on))*yuz; // dişler: önce ön sıra
  else a*=mix(.16,1.,smoothstep(-11.5,-6.5,on))*yuz*(1.+.45*vt.x);
  a*=1.-vt.w;
  o=vec4(a*guc,a*vt.y*guc,0.,1.);
}`;

const EL_V = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n; layout(location=2) in vec4 tur;
uniform vec4 K[${EL_KEMIKLERI.length * 3}]; uniform vec2 boyut; uniform float olcek;
out vec3 vn; out vec3 vr; flat out float vb;
void main(){
  int b=int(tur.x*255.+.5)*3; vec4 q=vec4(p,1.);
  vec3 k=vec3(dot(K[b],q),dot(K[b+1],q),dot(K[b+2],q));
  vn=vec3(dot(K[b].xyz,n),dot(K[b+1].xyz,n),dot(K[b+2].xyz,n))/olcek; vr=p; vb=float(b);
  gl_Position=vec4(k.x/boyut.x*2.-1.,1.-k.y/boyut.y*2.,0.,1.);
}`;
const EL_F = `#version 300 es
precision highp float; precision highp int;
in vec3 vn; in vec3 vr; flat in float vb; out vec4 o; uniform float guc;
${GURULTU}
void main(){
  float f=1.-abs(normalize(vn).z);
  // Kemiğin içindeki ince lifler: boyuna uzanan parlak telcikler
  float g=1.-abs(2.*gur(vr*vec3(6.,1.1,6.)+vb)-1.), h=1.-abs(2.*gur(vr*vec3(13.,2.2,13.)+vb*2.)-1.);
  float lif=pow(g,9.)*.75+pow(h,8.)*.45;
  float a=.045+.12*f+1.35*pow(f,2.3)+lif*.16*(1.-smoothstep(.3,.75,f));
  o=vec4(a*guc,0.,0.,1.);
}`;

// Yumuşak doku: el ve baş, pencerenin içinde koyulaşan bir gölge olarak görünür.
const DOKU_V = `#version 300 es
layout(location=0) in vec4 ab; layout(location=1) in vec4 r;
uniform vec2 boyut; out vec2 p; flat out vec4 vab,vr;
void main(){
  vec2 q=vec2(float(gl_VertexID&1)*2.-1.,float(gl_VertexID>>1)*2.-1.);
  vec2 a=ab.xy,b=ab.zw,d=b-a; float L=length(d); vec2 e=L>.001?d/L:vec2(1.,0.),n=vec2(-e.y,e.x);
  float R=max(r.x,r.y)*(1.+r.z)+2.;
  p=(a+b)*.5+e*q.x*(L*.5+R)+n*q.y*R; vab=ab; vr=r;
  gl_Position=vec4(p.x/boyut.x*2.-1.,1.-p.y/boyut.y*2.,0.,1.);
}`;
const DOKU_F = `#version 300 es
precision highp float; in vec2 p; flat in vec4 vab,vr; out vec4 o;
void main(){
  vec2 a=vab.xy,d=vab.zw-a; float q=dot(d,d),h=q>.0001?clamp(dot(p-a,d)/q,0.,1.):0.;
  float R=mix(vr.x,vr.y,h),u=length(p-a-d*h)/R;
  o=vec4((1.-smoothstep(1.-vr.z*.5,1.+vr.z,u))*vr.w);
}`;

const GORUNTU = `
uniform sampler2D video; uniform vec4 kirp; uniform float ayna;
vec3 kamera(vec2 u){ vec2 q=(u-kirp.zw)/kirp.xy; if(ayna>.5) q.x=1.-q.x; return texture(video,q).rgb; }
float isik(vec3 c){ return dot(c,vec3(.299,.587,.114)); }`;

const DIS_F = `#version 300 es
precision highp float; in vec2 u; out vec4 o; uniform float oran,karart; ${GORUNTU}
void main(){
  vec2 q=vec2(u.x,1.-u.y); vec3 c=kamera(q);
  float y=isik(c); c=mix(vec3(y),c,.88);
  c=pow(c,vec3(1.08))*vec3(.93,.875,.93)*karart+vec3(.012,.008,.014);
  vec2 d=(u-.5)*vec2(min(oran,1.4),1.); c*=1.-.42*smoothstep(.35,1.05,length(d)*1.25);
  o=vec4(c,1.);
}`;

// Pencerenin içi
const PENCERE_V = `#version 300 es
uniform vec4 kutu; uniform vec2 boyut; out vec2 s; out vec2 y;
void main(){ vec2 q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1)); y=q; s=kutu.xy+q*kutu.zw; gl_Position=vec4(s.x/boyut.x*2.-1.,1.-s.y/boyut.y*2.,0.,1.); }`;
const PENCERE_F = `#version 300 es
precision highp float; precision highp int; in vec2 s; in vec2 y; out vec4 o;
uniform sampler2D kemikler,doku; uniform vec2 boyut; uniform vec4 kutu; uniform float zaman,tarama,oran,karart; uniform int gorunum; ${GORUNTU} ${GURULTU}
void main(){
  vec2 u=s/boyut,t=vec2(u.x,1.-u.y);
  vec3 c=kamera(u); float l=isik(c);
  float d=texture(doku,t).r;
  vec2 k=texture(kemikler,t).rg;
  float a=k.r;
  float yay=textureLod(kemikler,t,2.5).r*.35+textureLod(kemikler,t,4.).r*.4+textureLod(kemikler,t,5.2).r*.3;
  float kum=kar(ivec3(ivec2(gl_FragCoord.xy),int(zaman*24.)))-.5;
  vec3 r;
  if(gorunum==0){
    // Canlı röntgen: deri koyulaşıp morarır, kemik ışır
    vec3 ic=mix(c*vec3(.90,.86,.92),vec3(l)*vec3(.90,.86,.95),.42)*karart;
    vec3 et=mix(c,vec3(l),.55)*vec3(.66,.55,.66)*.74+vec3(.030,.020,.036);
    r=mix(ic,et,d*.9);
    float b=1.-exp(-a*1.12);
    vec3 kc=mix(vec3(.68,.54,.74),vec3(1.,.97,1.),smoothstep(.18,.80,b));
    r=r*(1.-b*.42)+kc*b;
    r+=vec3(.66,.50,.74)*(1.-exp(-yay*.5))*.30*(1.-b*.7);
    r+=kum*.030;
  }else{
    // Film: gerçek röntgen filmi gibi; gorunum 2 aynısının tersi
    float et=.10+d*(.17+.20*smoothstep(.1,.8,l));
    float b=1.-exp(-a*1.05-yay*.10);
    float g=et*(1.-b*.35)+b*.92; g+=kum*.045*(1.1-g);
    vec2 q=abs(y-.5)*2.; g*=1.-.22*smoothstep(.72,1.,max(q.x,q.y));
    r=gorunum==1?mix(vec3(.018,.028,.040),vec3(.93,.985,1.),clamp(g,0.,1.)):mix(vec3(.90,.94,.95),vec3(.05,.06,.075),clamp(g*1.04,0.,1.));
  }
  if(tarama>=0.){ float m=(y.y-tarama)*kutu.w; r+=vec3(.86,.74,.98)*(exp(-abs(m)/2.2)*.85+exp(-max(-m,0.)/60.)*step(m,0.)*.16); }
  o=vec4(r,1.);
}`;

export function sahneKur(tuval) {
  const gl = tuval.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) return null;
  const kartBilgi = gl.getExtension('WEBGL_debug_renderer_info');
  const kart = String(gl.getParameter(kartBilgi ? kartBilgi.UNMASKED_RENDERER_WEBGL : gl.RENDERER));

  function program(vs, fs) {
    const p = gl.createProgram();
    for (const [tur, k] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(tur);
      gl.shaderSource(s, k);
      gl.compileShader(s);
      gl.attachShader(p, s);
      p[tur] = s;
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(p[gl.VERTEX_SHADER]) || gl.getShaderInfoLog(p[gl.FRAGMENT_SHADER]) || gl.getProgramInfoLog(p));
    const u = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const ad = gl.getActiveUniform(p, i).name;
      u[ad.replace(/\[0\]$/, '')] = gl.getUniformLocation(p, ad);
    }
    return { p, u };
  }
  const P = {
    kafa: program(KAFA_V, KAFA_F),
    el: program(EL_V, EL_F),
    doku: program(DOKU_V, DOKU_F),
    dis: program(TAM_EKRAN, DIS_F),
    pencere: program(PENCERE_V, PENCERE_F),
  };
  const bos = gl.createVertexArray();

  function doku(ic, w, h, dis, tip, suz = gl.LINEAR, kucuk = suz) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, ic, w, h, 0, dis, tip, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, kucuk);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, suz);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }

  // ---------------------------------------------------------------- kamera kareleri
  // Öndeki doku ekranda durur; arkadaki, takibi sürerken bekleyen karedir.
  const kare = [0, 1].map(() => ({ t: doku(gl.RGBA8, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE), w: 1, h: 1 }));
  function kareYukle(kaynak, w, h, beklet = false) {
    const k = kare[beklet ? 1 : 0];
    gl.bindTexture(gl.TEXTURE_2D, k.t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, kaynak);
    k.w = w;
    k.h = h;
  }
  const kareDegistir = () => kare.reverse();

  // ---------------------------------------------------------------- hedefler
  let W = 1;
  let H = 1;
  let kemikF = null;
  let dokuF = null;
  let kalite = 1; // kemik tuvalinin ekrana oranı
  let ornek = 4;

  function hedefleriKur() {
    for (const f of [kemikF, dokuF]) {
      if (!f) continue;
      gl.deleteFramebuffer(f.f);
      gl.deleteTexture(f.t);
      if (f.rb) {
        gl.deleteRenderbuffer(f.rb);
        gl.deleteFramebuffer(f.cok);
      }
    }
    const w = Math.max(2, Math.round(W * kalite));
    const h = Math.max(2, Math.round(H * kalite));
    kemikF = { w, h, t: doku(gl.RGBA16F, w, h, gl.RGBA, gl.HALF_FLOAT, gl.LINEAR, gl.LINEAR_MIPMAP_LINEAR), f: gl.createFramebuffer() };
    gl.bindFramebuffer(gl.FRAMEBUFFER, kemikF.f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, kemikF.t, 0);
    const n = Math.min(ornek, gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES)?.[0] ?? 0);
    if (n > 1) {
      kemikF.rb = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, kemikF.rb);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, gl.RGBA16F, w, h);
      kemikF.cok = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, kemikF.cok);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, kemikF.rb);
    }
    const dw = Math.max(2, Math.round(W / 6));
    const dh = Math.max(2, Math.round(H / 6));
    dokuF = { w: dw, h: dh, t: doku(gl.RGBA8, dw, dh, gl.RGBA, gl.UNSIGNED_BYTE), f: gl.createFramebuffer() };
    gl.bindFramebuffer(gl.FRAMEBUFFER, dokuF.f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, dokuF.t, 0);
  }

  function boyutla(w, h) {
    if (w === W && h === H && kemikF) return;
    W = tuval.width = Math.max(2, w);
    H = tuval.height = Math.max(2, h);
    hedefleriKur();
  }
  function kaliteAyarla(k, n) {
    if (k === kalite && n === ornek) return;
    kalite = k;
    ornek = n;
    hedefleriKur();
  }

  // ---------------------------------------------------------------- kemikler
  let kafaM = null;
  let elM = null;

  function ag(kose, normal, tur, ucgen) {
    const va = gl.createVertexArray();
    gl.bindVertexArray(va);
    const koy = (yer, veri, n, tip, norm) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, veri, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(yer);
      gl.vertexAttribPointer(yer, n, tip, norm, 0, 0);
    };
    koy(0, kose, 3, gl.FLOAT, false);
    koy(1, normal, 3, gl.BYTE, true);
    koy(2, tur, 4, gl.UNSIGNED_BYTE, true);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ucgen, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { va, n: ucgen.length };
  }
  function kemikYukle({ kafa, el }) {
    kafaM = ag(kafa.kose, kafa.normal, kafa.tur, kafa.ucgen);
    elM = ag(el.kose, el.normal, el.tur, el.ucgen);
  }

  const kapsulTampon = gl.createBuffer();
  const kapsulVA = gl.createVertexArray();
  gl.bindVertexArray(kapsulVA);
  gl.bindBuffer(gl.ARRAY_BUFFER, kapsulTampon);
  for (const i of [0, 1]) {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16);
    gl.vertexAttribDivisor(i, 1);
  }
  gl.bindVertexArray(null);

  // ---------------------------------------------------------------- çizim

  const m3 = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]]; // satır dizisinden sütun dizisine

  // s: { olcek (css px -> tuval px), yer, pencereler, kafa, eller, doku, gorunum, zaman, karart }
  function ciz(s) {
    if (gl.isContextLost() || !kemikF) return;
    const g = s.olcek;
    const yer = s.yer;
    const kirp = [(yer.vw * yer.s) / yer.W, (yer.vh * yer.s) / yer.H, yer.ox / yer.W, yer.oy / yer.H];
    const pen = s.pencereler.filter((p) => p.w > 1 && p.h > 1);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    gl.colorMask(true, true, true, true);

    if (pen.length) {
      // 1) Kemikler, yalnız pencerelerin kapladığı alanda
      const f = kemikF;
      const kx = (f.w / W) * g;
      const ky = (f.h / H) * g;
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (const p of pen) {
        x0 = Math.min(x0, p.x);
        y0 = Math.min(y0, p.y);
        x1 = Math.max(x1, p.x + p.w);
        y1 = Math.max(y1, p.y + p.h);
      }
      const sx = Math.max(0, Math.floor(x0 * kx) - 2);
      const sy = Math.max(0, Math.floor(f.h - y1 * ky) - 2);
      const sw = Math.min(f.w, Math.ceil(x1 * kx) + 2) - sx;
      const sh = Math.min(f.h, Math.ceil(f.h - y0 * ky) + 2) - sy;
      gl.bindFramebuffer(gl.FRAMEBUFFER, f.cok || f.f);
      gl.viewport(0, 0, f.w, f.h);
      gl.disable(gl.SCISSOR_TEST);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      if (sw > 0 && sh > 0) {
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(sx, sy, sw, sh);
        gl.enable(gl.BLEND);
        gl.blendEquation(gl.FUNC_ADD);
        gl.blendFunc(gl.ONE, gl.ONE);
        if (kafaM && s.kafa?.guc > 0.01) {
          const k = s.kafa;
          const { p, u } = P.kafa;
          gl.useProgram(p);
          gl.uniformMatrix3fv(u.R, false, m3(k.R));
          gl.uniform3fv(u.T, k.t);
          gl.uniform2f(u.odak, k.odak / k.oran, k.odak);
          // görüntü -1..1 -> ekran -1..1 (aynalama burada)
          const ax = kirp[0] * (yer.ayna ? -1 : 1);
          gl.uniform4f(u.yer, ax, kirp[1], (kirp[2] + kirp[0] / 2) * 2 - 1, 1 - (kirp[3] + kirp[1] / 2) * 2);
          gl.uniform3fv(u.oturt, k.oturt.flatMap((o) => [o.y, o.fark, o.en]));
          gl.uniform2fv(u.eksen, k.eksen);
          gl.uniform4fv(u.cene, ceneSayilari(k.cene));
          gl.uniformMatrix3fv(u.boyun, false, m3(k.boyun));
          gl.uniform3fv(u.pivot, k.pivot);
          gl.uniform1f(u.guc, k.guc);
          gl.bindVertexArray(kafaM.va);
          gl.drawElements(gl.TRIANGLES, kafaM.n, gl.UNSIGNED_INT, 0);
        }
        if (elM)
          for (const e of s.eller) {
            if (e.guc < 0.01) continue;
            const { p, u } = P.el;
            gl.useProgram(p);
            gl.uniform4fv(u.K, e.K);
            gl.uniform2f(u.boyut, yer.W, yer.H);
            gl.uniform1f(u.olcek, e.olcek);
            gl.uniform1f(u.guc, e.guc);
            gl.bindVertexArray(elM.va);
            gl.drawElements(gl.TRIANGLES, elM.n, gl.UNSIGNED_INT, 0);
          }
        gl.disable(gl.SCISSOR_TEST);
      }
      if (f.cok) {
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, f.cok);
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, f.f);
        gl.blitFramebuffer(0, 0, f.w, f.h, 0, 0, f.w, f.h, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      }
      gl.bindTexture(gl.TEXTURE_2D, f.t);
      gl.generateMipmap(gl.TEXTURE_2D);

      // 2) Yumuşak doku gölgesi
      gl.bindFramebuffer(gl.FRAMEBUFFER, dokuF.f);
      gl.viewport(0, 0, dokuF.w, dokuF.h);
      gl.clear(gl.COLOR_BUFFER_BIT);
      if (s.doku.length) {
        gl.enable(gl.BLEND);
        gl.blendEquation(gl.MAX);
        const { p, u } = P.doku;
        gl.useProgram(p);
        gl.uniform2f(u.boyut, yer.W, yer.H);
        gl.bindVertexArray(kapsulVA);
        gl.bindBuffer(gl.ARRAY_BUFFER, kapsulTampon);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(s.doku), gl.DYNAMIC_DRAW);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, s.doku.length / 8);
        gl.blendEquation(gl.FUNC_ADD);
      }
    }

    // 3) Ekrana: önce kamera, sonra pencereler
    gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, W, H);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, kare[0].t);
    const goruntu = (u) => {
      gl.uniform1i(u.video, 0);
      gl.uniform4fv(u.kirp, kirp);
      gl.uniform1f(u.ayna, yer.ayna ? 1 : 0);
      gl.uniform1f(u.oran, yer.W / yer.H);
      gl.uniform1f(u.karart, s.karart);
    };
    gl.useProgram(P.dis.p);
    goruntu(P.dis.u);
    gl.bindVertexArray(bos);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    if (pen.length) {
      const { p, u } = P.pencere;
      gl.useProgram(p);
      goruntu(u);
      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, kemikF.t);
      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, dokuF.t);
      gl.activeTexture(gl.TEXTURE0);
      gl.uniform1i(u.kemikler, 1);
      gl.uniform1i(u.doku, 2);
      gl.uniform2f(u.boyut, yer.W, yer.H);
      gl.uniform1f(u.zaman, s.zaman % 600);
      gl.uniform1i(u.gorunum, s.gorunum);
      for (const q of pen) {
        gl.uniform4f(u.kutu, q.x, q.y, q.w, q.h);
        gl.uniform1f(u.tarama, q.tarama ?? -1);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
    }
    gl.bindVertexArray(null);
  }

  return { gl, boyutla, kaliteAyarla, kareYukle, kareDegistir, kemikYukle, ciz, kart, kartVar: !/swiftshader|llvmpipe|software|basic render/i.test(kart), get kalite() { return kalite; } };
}
