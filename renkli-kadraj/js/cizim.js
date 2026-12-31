// Çizim (WebGL2): kamera görüntüsü, pencerenin içindeki renk ve el iskeleti.

import { kenarlar } from './pencere.js';

// Pencerenin rengi örnek videodan ölçüldü: parlaklık 0'dan 1'e çıkarken renk tonu 1,5 tur
// geriye döner, bütün tonlar saniyede 0,06 tur (21°) kayar. Doygunluk hep tamdır.
const TON_HIZI = 0.06;
const TON_BASI = 0.32;

const RESIM_V = `#version 300 es
out vec2 u;
void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); u=vec2(p.x,1.-p.y); gl_Position=vec4(p*2.-1.,0.,1.); }`;
const RESIM_F = `#version 300 es
precision highp float;
in vec2 u; out vec4 o;
uniform sampler2D kamera; uniform vec4 yer; uniform vec2 boyut;
uniform vec3 kenar[4]; uniform int say; uniform float acik,faz;
void main(){
  vec3 k=texture(kamera,yer.xy+yer.zw*u).rgb;
  float d=-1e4;
  for(int i=0;i<say;i++) d=max(d,dot(kenar[i].xy,u*boyut)+kenar[i].z);
  float ic=say>2?clamp(.5-d,0.,1.)*acik:0.;
  float ton=faz-1.5*dot(k,vec3(.299,.587,.114));
  vec3 renk=clamp(abs(fract(ton+vec3(0.,2./3.,1./3.))*6.-3.)-1.,0.,1.);
  o=vec4(mix(k,renk,ic),1.);
}`;

// İskelet parçası: a'dan b'ye uzanan yuvarlak uçlu çizgi; a=b ise nokta
const KEMIK_V = `#version 300 es
layout(location=0) in vec4 ab; layout(location=1) in vec2 ra; layout(location=2) in vec3 renk;
uniform vec2 boyut;
out vec2 p; flat out vec4 vab; flat out vec2 vra; flat out vec3 vrenk;
void main(){
  vec2 q=vec2(float(gl_VertexID&1)*2.-1.,float(gl_VertexID>>1)*2.-1.);
  vec2 a=ab.xy,d=ab.zw-a; float L=length(d),R=ra.x+1.;
  vec2 e=L>.001?d/L:vec2(1.,0.),n=vec2(-e.y,e.x);
  p=a+d*.5+e*q.x*(L*.5+R)+n*q.y*R;
  vab=ab; vra=ra; vrenk=renk;
  gl_Position=vec4(p.x/boyut.x*2.-1.,1.-p.y/boyut.y*2.,0.,1.);
}`;
const KEMIK_F = `#version 300 es
precision highp float;
in vec2 p; flat in vec4 vab; flat in vec2 vra; flat in vec3 vrenk; out vec4 o;
void main(){
  vec2 ba=vab.zw-vab.xy; float q=dot(ba,ba);
  float h=q>.0001?clamp(dot(p-vab.xy,ba)/q,0.,1.):0.;
  float g=clamp(vra.x+.5-length(p-vab.xy-ba*h),0.,1.)*vra.y;
  o=vec4(vrenk*g,g);
}`;

const KEMIKLER = [
  [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [0, 17], [17, 18], [18, 19], [19, 20],
];
const KIRMIZI = [0.93, 0.11, 0.14];
const YESIL = [0.24, 0.97, 0.2];
// Videodaki kalınlıklar, avuç boyuna oranla
const CIZGI = 0.021;
const NOKTA = 0.047;
const ADIM = 9;
const EN_COK = 4 * 42;

export class Sahne {
  constructor(tuval) {
    this.tuval = tuval;
    this.veri = new Float32Array(EN_COK * ADIM);
    const gl = tuval.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('WebGL2 açılamadı');
    this.gl = gl;
    this._kur();
    tuval.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.yitik = true;
    });
    tuval.addEventListener('webglcontextrestored', () => {
      this._kur();
      this.yitik = false;
    });
  }

  _program(v, f) {
    const gl = this.gl;
    const p = gl.createProgram();
    for (const [tur, kaynak] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) {
      const s = gl.createShader(tur);
      gl.shaderSource(s, kaynak);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    return { p, u: new Proxy({}, { get: (o, ad) => (o[ad] ??= gl.getUniformLocation(p, ad)) }) };
  }

  _kur() {
    const gl = this.gl;
    this.pResim = this._program(RESIM_V, RESIM_F);
    this.pKemik = this._program(KEMIK_V, KEMIK_F);
    this.bos = gl.createVertexArray();
    this.vao = gl.createVertexArray();
    this.tampon = gl.createBuffer();
    gl.bindVertexArray(this.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.tampon);
    gl.bufferData(gl.ARRAY_BUFFER, this.veri.byteLength, gl.DYNAMIC_DRAW);
    for (const [k, n, o] of [[0, 4, 0], [1, 2, 4], [2, 3, 6]]) {
      gl.enableVertexAttribArray(k);
      gl.vertexAttribPointer(k, n, gl.FLOAT, false, ADIM * 4, o * 4);
      gl.vertexAttribDivisor(k, 1);
    }
    gl.bindVertexArray(null);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    // Gösterilen, takipte olan ve sırada bekleyen kareler ayrı dokularda durur.
    this.dokular = [0, 1, 2].map(() => {
      const d = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, d);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([20, 19, 18, 255]));
      for (const [ad, deger] of [
        [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
        [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      ]) gl.texParameteri(gl.TEXTURE_2D, ad, deger);
      return d;
    });
    this.goster = 0;
  }

  // w, h: tuvalin sayfadaki boyu. Kayıt için piksel sayısı çift tutulur ve Full HD'yi aşmaz.
  boyutla(w, h, dpr) {
    const oran = Math.min(dpr, Math.sqrt(2.07e6 / (w * h)));
    const [en, boy] = [w, h].map((x) => Math.max(2, Math.round((x * oran) / 2) * 2));
    if (this.tuval.width !== en || this.tuval.height !== boy) {
      this.tuval.width = en;
      this.tuval.height = boy;
    }
    this.oran = en / w;
  }

  // Görüntüyü yükler ve gösterir. takipte verilirse kare gösterilmeden bekletilir; dönen numara
  // takibin sonucu gelince kareGoster'e verilir. takipte: o an takipte olan karenin numarası.
  kareYukle(kaynak, takipte) {
    const gl = this.gl;
    const no = takipte === undefined ? this.goster : [0, 1, 2].find((i) => i !== this.goster && i !== takipte);
    gl.bindTexture(gl.TEXTURE_2D, this.dokular[no]);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, kaynak);
    return no;
  }

  kareGoster(no) {
    this.goster = no;
  }

  // yer: [x0, y0, en, boy], görüntünün tuvale düşen bölümü (0-1). Ölçüler sayfa pikselidir.
  ciz({ yer, eller, pencere, iskelet, t }) {
    if (this.yitik) return;
    const { gl, tuval, oran, veri } = this;
    gl.viewport(0, 0, tuval.width, tuval.height);

    const { p, u } = this.pResim;
    gl.useProgram(p);
    gl.bindVertexArray(this.bos);
    gl.bindTexture(gl.TEXTURE_2D, this.dokular[this.goster]);
    gl.uniform4f(u.yer, ...yer);
    gl.uniform2f(u.boyut, tuval.width, tuval.height);
    const k = pencere?.acik > 0 ? kenarlar(pencere.kose) : [];
    gl.uniform1i(u.say, k.length);
    if (k.length) gl.uniform3fv(u['kenar[0]'], k.flatMap(([x, y, c]) => [x, y, c * oran]));
    gl.uniform1f(u.acik, pencere?.acik ?? 0);
    gl.uniform1f(u.faz, (((TON_BASI - TON_HIZI * t) % 1) + 1) % 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    let n = 0;
    const parca = (a, b, r, renk, alfa) => {
      if (n < EN_COK) veri.set([a.x * oran, a.y * oran, b.x * oran, b.y * oran, r * oran, alfa, ...renk], n++ * ADIM);
    };
    if (iskelet)
      for (const { nokta, boy, gorunum = 1 } of eller) {
        for (const [a, b] of KEMIKLER) parca(nokta[a], nokta[b], Math.max(0.9, boy * CIZGI), KIRMIZI, gorunum);
        for (const q of nokta) parca(q, q, Math.max(1.8, boy * NOKTA), YESIL, gorunum);
      }
    if (!n) return;
    gl.useProgram(this.pKemik.p);
    gl.uniform2f(this.pKemik.u.boyut, tuval.width, tuval.height);
    gl.bindVertexArray(this.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.tampon);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, veri.subarray(0, n * ADIM));
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  }
}
