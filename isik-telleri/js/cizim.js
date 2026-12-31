// Çizim motoru (WebGL2): kamera görüntüsünü karartır, üstüne ışıkları toplar,
// parlayan yerleri yayar ve ışıkların odayı aydınlatmasını hesaplar.
// WebGL2 yoksa sade bir 2B yedek kullanılır.

const TAM_EKRAN = `#version 300 es
out vec2 u;
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); u=p; gl_Position=vec4(p*2.-1.,0.,1.); }`;

// Işık parçası: a'dan b'ye uzanan kapsül, nokta (a=b) ya da halka
const PARCA_V = `#version 300 es
layout(location=0) in vec4 ab; layout(location=1) in vec4 rg; layout(location=2) in vec4 pr; layout(location=3) in vec2 ek;
uniform vec2 boyut;
out vec2 p; flat out vec4 vab,vrg,vpr; flat out vec2 vek;
void main(){
  vec2 q=vec2(float(gl_VertexID&1)*2.-1.,float(gl_VertexID>>1)*2.-1.);
  vec2 a=ab.xy,b=ab.zw,d=b-a; float L=length(d);
  vec2 e=L>.001?d/L:vec2(1.,0.),n=vec2(-e.y,e.x);
  float R=pr.z+max(pr.x,pr.y)*2.6+pr.w*4.5;
  p=(a+b)*.5+e*q.x*(L*.5+R)+n*q.y*R;
  vab=ab; vrg=rg; vpr=pr; vek=ek;
  gl_Position=vec4(p.x/boyut.x*2.-1.,1.-p.y/boyut.y*2.,0.,1.);
}`;
const PARCA_F = `#version 300 es
precision highp float;
in vec2 p; flat in vec4 vab,vrg,vpr; flat in vec2 vek; out vec4 o;
void main(){
  vec2 a=vab.xy,ba=vab.zw-a; float q=dot(ba,ba);
  float h=q>.0001?clamp(dot(p-a,ba)/q,0.,1.):0.;
  float d=length(p-a-ba*h);
  if(vpr.z>0.) d=abs(length(p-a)-vpr.z);
  float r=mix(vpr.x,vpr.y,h),g=mix(vrg.w,vek.x,h);
  float c=exp(-d*d/max(r*r,.04));
  float z=vpr.w>0.?exp(-d/vpr.w)*(1.-smoothstep(2.8,4.5,d/vpr.w)):0.;
  o=vec4((mix(vrg.rgb,vec3(1.),vek.y)*c+vrg.rgb*z*.36)*g,1.);
}`;

// Şerit: titreşen tel
const SERIT_V = `#version 300 es
layout(location=0) in vec2 yer; layout(location=1) in vec3 uvL; layout(location=2) in vec4 rg; layout(location=3) in vec2 rr;
uniform vec2 boyut;
out vec3 v; out vec4 c; out vec2 r;
void main(){ v=uvL; c=rg; r=rr; gl_Position=vec4(yer.x/boyut.x*2.-1.,1.-yer.y/boyut.y*2.,0.,1.); }`;
const SERIT_F = `#version 300 es
precision highp float;
in vec3 v; in vec4 c; in vec2 r; out vec4 o;
void main(){
  float d=length(vec2(max(max(-v.x,v.x-v.z),0.),v.y));
  float k=exp(-d*d/(r.x*r.x));
  float h=r.y>0.?exp(-d/r.y)*(1.-smoothstep(3.,4.6,d/r.y)):0.;
  o=vec4((mix(c.rgb,vec3(1.),.8)*k*1.5+c.rgb*h*.36)*c.a,1.);
}`;

const KUCULT_F = `#version 300 es
precision highp float; in vec2 u; out vec4 o; uniform sampler2D k; uniform vec2 px;
void main(){ o=(texture(k,u+px*vec2(-1,-1))+texture(k,u+px*vec2(1,-1))+texture(k,u+px*vec2(-1,1))+texture(k,u+px*vec2(1,1)))*.25; }`;
const BUYUT_F = `#version 300 es
precision highp float; in vec2 u; out vec4 o; uniform sampler2D k; uniform vec2 px; uniform float g;
void main(){
  vec3 s=texture(k,u).rgb*4.;
  s+=(texture(k,u+px*vec2(1,0)).rgb+texture(k,u-px*vec2(1,0)).rgb+texture(k,u+px*vec2(0,1)).rgb+texture(k,u-px*vec2(0,1)).rgb)*2.;
  s+=texture(k,u+px).rgb+texture(k,u-px).rgb+texture(k,u+px*vec2(1,-1)).rgb+texture(k,u+px*vec2(-1,1)).rgb;
  o=vec4(s/16.*g,1.);
}`;

const BIRLESTIR_F = `#version 300 es
precision highp float; in vec2 u; out vec4 o;
uniform sampler2D kamera,isik,yayik,genis; uniform vec4 yer; uniform float kare,karart; uniform vec2 boyut; uniform float an;
void main(){
  vec2 y=vec2(yer.x+yer.y*u.x,yer.z+yer.w*(1.-u.y));
  vec3 k=texture(kamera,y).rgb;
  k=mix(k,k*k*(3.-2.*k),.2);
  float gri=dot(k,vec3(.3,.59,.11));
  vec3 oda=(mix(vec3(gri),k,.84)*vec3(1.02,.925,.965)+vec3(.05,.042,.047))*karart;
  vec2 m=u-.5; float kenar=1.-dot(m,m)*.4;
  oda*=kenar;
  vec3 g=texture(isik,u).rgb,b=texture(yayik,u).rgb,w=texture(genis,u).rgb;
  // Işıklar yakınlarındaki eli ve yüzü gerçekten aydınlatır.
  oda+=k*min(w*.55,vec3(.6));
  vec3 parla=g+b*.26;
  vec3 c=oda+(1.-oda*.75)*(1.-exp(-parla*1.25));
  float n=fract(sin(dot(gl_FragCoord.xy+fract(an)*61.,vec2(12.9898,78.233)))*43758.5453);
  o=vec4(c*kare+(n-.5)/255.,1.);
}`;

const PARCA_ADIM = 14;
const SERIT_ADIM = 11;
const EN_COK_PARCA = 6000;
const EN_COK_KOSE = 16000;
const KAT = 6;

export function sahneKur(tuval) {
  try {
    return new Isik(tuval);
  } catch (h) {
    console.warn('WebGL2 yok, sade çizime geçildi:', h.message);
    return new Sade(tuval);
  }
}

class Taban {
  boyutla(W, H, dpr) {
    this.W = W;
    this.H = H;
    this.dpr = dpr;
    // Çok büyük ekranda ekran kartını yormamak için piksel sayısı sınırlı
    this.oran = Math.min(dpr, Math.sqrt(2.3e6 / (W * H))) * (this.kalite ?? 1);
    const w = Math.max(2, Math.round(W * this.oran));
    const h = Math.max(2, Math.round(H * this.oran));
    if (this.tuval.width !== w || this.tuval.height !== h) {
      this.tuval.width = w;
      this.tuval.height = h;
      this._hedefler?.();
    }
  }
  nokta(x, y, renk, guc, r, hale = 0, beyaz = 0.7) {
    this.parca(x, y, x, y, renk, guc, guc, r, r, hale, beyaz);
  }
  halka(x, y, R, renk, guc, kalinlik, hale = 0) {
    this.parca(x, y, x, y, renk, guc, guc, kalinlik, kalinlik, hale, 0.35, R);
  }
}

class Isik extends Taban {
  constructor(tuval) {
    super();
    this.tuval = tuval;
    this.kalite = 1;
    const gl = tuval.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('webgl2 bağlamı açılamadı');
    this.gl = gl;
    this.parcaVeri = new Float32Array(EN_COK_PARCA * PARCA_ADIM);
    this.seritVeri = new Float32Array(EN_COK_KOSE * SERIT_ADIM);
    this._kur();
    tuval.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.yitik = true;
    });
    tuval.addEventListener('webglcontextrestored', () => {
      this._kur();
      this._hedefler();
      this.yitik = false;
    });
  }

  _program(v, f) {
    const gl = this.gl;
    const p = gl.createProgram();
    for (const [tur, kaynak] of [
      [gl.VERTEX_SHADER, v],
      [gl.FRAGMENT_SHADER, f],
    ]) {
      const s = gl.createShader(tur);
      gl.shaderSource(s, kaynak);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    const yer = {};
    const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (let i = 0; i < n; i++) {
      const ad = gl.getActiveUniform(p, i).name;
      yer[ad] = gl.getUniformLocation(p, ad);
    }
    return { p, yer };
  }

  _kur() {
    const gl = this.gl;
    this.hdr = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
    this.pParca = this._program(PARCA_V, PARCA_F);
    this.pSerit = this._program(SERIT_V, SERIT_F);
    this.pKucult = this._program(TAM_EKRAN, KUCULT_F);
    this.pBuyut = this._program(TAM_EKRAN, BUYUT_F);
    this.pBirles = this._program(TAM_EKRAN, BIRLESTIR_F);
    this.bos = gl.createVertexArray();

    this.vaoParca = gl.createVertexArray();
    this.bufParca = gl.createBuffer();
    gl.bindVertexArray(this.vaoParca);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufParca);
    gl.bufferData(gl.ARRAY_BUFFER, this.parcaVeri.byteLength, gl.DYNAMIC_DRAW);
    [
      [0, 4, 0],
      [1, 4, 4],
      [2, 4, 8],
      [3, 2, 12],
    ].forEach(([k, n, o]) => {
      gl.enableVertexAttribArray(k);
      gl.vertexAttribPointer(k, n, gl.FLOAT, false, PARCA_ADIM * 4, o * 4);
      gl.vertexAttribDivisor(k, 1);
    });

    this.vaoSerit = gl.createVertexArray();
    this.bufSerit = gl.createBuffer();
    gl.bindVertexArray(this.vaoSerit);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufSerit);
    gl.bufferData(gl.ARRAY_BUFFER, this.seritVeri.byteLength, gl.DYNAMIC_DRAW);
    [
      [0, 2, 0],
      [1, 3, 2],
      [2, 4, 5],
      [3, 2, 9],
    ].forEach(([k, n, o]) => {
      gl.enableVertexAttribArray(k);
      gl.vertexAttribPointer(k, n, gl.FLOAT, false, SERIT_ADIM * 4, o * 4);
    });
    gl.bindVertexArray(null);

    // Gösterilen kare ile takibi süren kare ayrı dokularda durur.
    this.kameralar = [0, 1].map(() => {
      const d = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, d);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([90, 78, 84, 255]));
      this._doku(gl.LINEAR);
      return { d, w: 1, h: 1 };
    });
    this.goster = 0;
  }

  _doku(suz) {
    const gl = this.gl;
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, suz);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, suz);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  }

  _hedefler() {
    const gl = this.gl;
    for (const h of this.hedef || []) {
      gl.deleteTexture(h.d);
      gl.deleteFramebuffer(h.f);
    }
    this.hedef = [];
    let w = this.tuval.width;
    let h = this.tuval.height;
    for (let i = 0; i <= KAT; i++) {
      const d = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, d);
      if (this.hdr) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null);
      else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      this._doku(gl.LINEAR);
      const f = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, d, 0);
      if (i === 0 && this.hdr && gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
        this.hdr = false;
        gl.deleteTexture(d);
        gl.deleteFramebuffer(f);
        return this._hedefler();
      }
      this.hedef.push({ d, f, w, h });
      w = Math.max(2, w >> 1);
      h = Math.max(2, h >> 1);
    }
  }

  // Kamera karesini yükler. gizli: takip sonucu gelene dek gösterme.
  kareYukle(kaynak, w, h, gizli = false) {
    const gl = this.gl;
    const k = this.kameralar[gizli ? 1 - this.goster : this.goster];
    gl.bindTexture(gl.TEXTURE_2D, k.d);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, kaynak);
    k.w = w;
    k.h = h;
  }

  kareDegistir() {
    this.goster = 1 - this.goster;
  }

  basla() {
    this.nParca = 0;
    this.nKose = 0;
    this.seritler = [];
  }

  parca(ax, ay, bx, by, renk, gA, gB, rA, rB, hale = 0, beyaz = 0.6, halka = 0) {
    if (this.nParca >= EN_COK_PARCA || (gA <= 0.002 && gB <= 0.002)) return;
    const v = this.parcaVeri;
    let i = this.nParca++ * PARCA_ADIM;
    v[i++] = ax;
    v[i++] = ay;
    v[i++] = bx;
    v[i++] = by;
    v[i++] = renk[0];
    v[i++] = renk[1];
    v[i++] = renk[2];
    v[i++] = gA;
    v[i++] = rA;
    v[i++] = rB;
    v[i++] = halka;
    v[i++] = hale;
    v[i++] = gB;
    v[i] = beyaz;
  }

  // xs, ys: orta çizgi noktaları
  serit(xs, ys, n, renk, guc, rc, rh) {
    if (this.nKose + n * 2 + 4 > EN_COK_KOSE) return;
    const v = this.seritVeri;
    const R = Math.max(rc * 2.6, rh * 4.6);
    let L = 0;
    for (let i = 1; i < n; i++) L += Math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]);
    const ilk = this.nKose;
    let yol = 0;
    const kose = (x, y, nx, ny, u) => {
      for (const yan of [-1, 1]) {
        let i = this.nKose++ * SERIT_ADIM;
        v[i++] = x + nx * R * yan;
        v[i++] = y + ny * R * yan;
        v[i++] = u;
        v[i++] = R * yan;
        v[i++] = L;
        v[i++] = renk[0];
        v[i++] = renk[1];
        v[i++] = renk[2];
        v[i++] = guc;
        v[i++] = rc;
        v[i] = rh;
      }
    };
    for (let i = 0; i < n; i++) {
      const o = Math.max(0, i - 1);
      const s = Math.min(n - 1, i + 1);
      let tx = xs[s] - xs[o];
      let ty = ys[s] - ys[o];
      const b = Math.hypot(tx, ty) || 1;
      tx /= b;
      ty /= b;
      if (i) yol += Math.hypot(xs[i] - xs[i - 1], ys[i] - ys[i - 1]);
      if (i === 0) kose(xs[0] - tx * R, ys[0] - ty * R, -ty, tx, -R);
      kose(xs[i], ys[i], -ty, tx, yol);
      if (i === n - 1) kose(xs[i] + tx * R, ys[i] + ty * R, -ty, tx, L + R);
    }
    this.seritler.push([ilk, this.nKose - ilk]);
  }

  bitir({ yer, karart = 0.45, kare = 1, an = 0 }) {
    if (this.yitik) return;
    const gl = this.gl;
    const [ana] = this.hedef;
    gl.bindFramebuffer(gl.FRAMEBUFFER, ana.f);
    gl.viewport(0, 0, ana.w, ana.h);
    gl.clearColor(0, 0, 0, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);

    if (this.nKose) {
      gl.useProgram(this.pSerit.p);
      gl.uniform2f(this.pSerit.yer.boyut, this.W, this.H);
      gl.bindVertexArray(this.vaoSerit);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.bufSerit);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.seritVeri.subarray(0, this.nKose * SERIT_ADIM));
      for (const [ilk, n] of this.seritler) gl.drawArrays(gl.TRIANGLE_STRIP, ilk, n);
    }
    if (this.nParca) {
      gl.useProgram(this.pParca.p);
      gl.uniform2f(this.pParca.yer.boyut, this.W, this.H);
      gl.bindVertexArray(this.vaoParca);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.bufParca);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.parcaVeri.subarray(0, this.nParca * PARCA_ADIM));
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.nParca);
    }

    gl.bindVertexArray(this.bos);
    gl.disable(gl.BLEND);
    gl.activeTexture(gl.TEXTURE0);
    gl.useProgram(this.pKucult.p);
    for (let i = 1; i <= KAT; i++) {
      const k = this.hedef[i - 1];
      const h = this.hedef[i];
      gl.bindFramebuffer(gl.FRAMEBUFFER, h.f);
      gl.viewport(0, 0, h.w, h.h);
      gl.bindTexture(gl.TEXTURE_2D, k.d);
      gl.uniform2f(this.pKucult.yer.px, 1 / k.w, 1 / k.h);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.enable(gl.BLEND);
    gl.useProgram(this.pBuyut.p);
    for (let i = KAT; i > 1; i--) {
      const k = this.hedef[i];
      const h = this.hedef[i - 1];
      gl.bindFramebuffer(gl.FRAMEBUFFER, h.f);
      gl.viewport(0, 0, h.w, h.h);
      gl.bindTexture(gl.TEXTURE_2D, k.d);
      gl.uniform2f(this.pBuyut.yer.px, 1 / k.w, 1 / k.h);
      gl.uniform1f(this.pBuyut.yer.g, 0.82);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.disable(gl.BLEND);

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.tuval.width, this.tuval.height);
    const { p, yer: k } = this.pBirles;
    gl.useProgram(p);
    [
      [this.kameralar[this.goster].d, k.kamera],
      [ana.d, k.isik],
      [this.hedef[1].d, k.yayik],
      [this.hedef[Math.min(4, KAT)].d, k.genis],
    ].forEach(([d, u], i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, d);
      gl.uniform1i(u, i);
    });
    gl.uniform4f(k.yer, ...yer);
    gl.uniform1f(k.karart, karart);
    gl.uniform1f(k.kare, kare);
    gl.uniform2f(k.boyut, this.W, this.H);
    gl.uniform1f(k.an, an);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindVertexArray(null);
  }
}

// ------------------------------------------------------------------ sade yedek

const renkYaz = (r, a) => `rgba(${(r[0] * 255) | 0},${(r[1] * 255) | 0},${(r[2] * 255) | 0},${Math.min(1, a).toFixed(3)})`;

class Sade extends Taban {
  constructor(tuval) {
    super();
    this.tuval = tuval;
    this.c = tuval.getContext('2d');
    this.kaynaklar = [null, null];
    this.goster = 0;
    this.sade = true;
  }
  kareYukle(kaynak, w, h, gizli = false) {
    const i = gizli ? 1 - this.goster : this.goster;
    const k = (this.kaynaklar[i] ??= document.createElement('canvas'));
    k.width = Math.min(w, 960);
    k.height = Math.round((k.width * h) / w);
    k.getContext('2d').drawImage(kaynak, 0, 0, k.width, k.height);
  }
  kareDegistir() {
    this.goster = 1 - this.goster;
  }
  basla() {
    this.is = [];
  }
  parca(ax, ay, bx, by, renk, gA, gB, rA, rB, hale = 0, beyaz = 0.6, halka = 0) {
    this.is.push([ax, ay, bx, by, renk, (gA + gB) / 2, (rA + rB) / 2, hale, beyaz, halka]);
  }
  serit(xs, ys, n, renk, guc, rc, rh) {
    const yol = new Path2D();
    for (let i = 0; i < n; i++) yol.lineTo(xs[i], ys[i]);
    this.is.push([yol, renk, guc, rc, rh]);
  }
  bitir({ yer, karart = 0.45, kare = 1 }) {
    const { c, W, H } = this;
    c.setTransform(this.oran, 0, 0, this.oran, 0, 0);
    c.globalCompositeOperation = 'source-over';
    c.fillStyle = '#2c2428';
    c.fillRect(0, 0, W, H);
    const k = this.kaynaklar[this.goster];
    if (k) {
      const [x0, ex, y0, ey] = yer;
      c.save();
      c.globalAlpha = Math.min(1, karart * 1.1) * kare;
      const w = W / Math.abs(ex);
      const h = H / ey;
      if (ex < 0) {
        c.translate(W, 0);
        c.scale(-1, 1);
        c.drawImage(k, -(x0 + ex) * w, -y0 * h, w, h);
      } else c.drawImage(k, -x0 * w, -y0 * h, w, h);
      c.restore();
    }
    c.globalCompositeOperation = 'lighter';
    c.lineCap = 'round';
    for (const i of this.is) {
      if (i.length === 5) {
        const [yol, renk, guc, rc, rh] = i;
        for (const [g, a] of [
          [rh * 3, 0.1],
          [rh * 1.5, 0.2],
          [rc * 2.4, 0.9],
        ]) {
          c.lineWidth = g;
          c.strokeStyle = renkYaz(renk, a * guc);
          c.stroke(yol);
        }
        continue;
      }
      const [ax, ay, bx, by, renk, g, r, hale, , halka] = i;
      c.beginPath();
      if (halka) c.arc(ax, ay, halka, 0, 7);
      else {
        c.moveTo(ax, ay);
        c.lineTo(bx + 0.01, by);
      }
      if (hale) {
        c.lineWidth = hale * 2.6;
        c.strokeStyle = renkYaz(renk, 0.16 * g);
        c.stroke();
      }
      c.lineWidth = Math.max(1, r * 2);
      c.strokeStyle = renkYaz(renk.map((v) => (v + 1) / 2), g * 0.8);
      c.stroke();
    }
  }
}
