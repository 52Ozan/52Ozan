// Görüntü motoru (WebGL2): kamera görüntüsünün üstüne röntgen kafatası, kesit yüzeyleri,
// duman, ışıklı çizgiler ve parlama.

import { cik, ekle, ic, olc, bir, capraz } from './mat.js';
import * as G from './golge.js';

// Bölge renkleri (etiket numarasına göre)
const onalti = (s) => [1, 3, 5].map((i) => (parseInt(s.slice(i, i + 2), 16) / 255) ** 1.25);
export const BOLGE_RENK = [
  '#000000', '#ff9c1e', '#4da3ff', '#ef3b32', '#9a5cf0', '#f46fd0', '#ff93c4', '#6fe08a', '#55e6ee', '#fbe62e', '#f3f04a', '#3fd6a2',
  '#12a58a', '#5b8cff', '#2f9c8c', '#69c7b4', '#3f7fe8', '#e9f3ff', '#0b0b10', '#0b0b10', '#121318', '#d8dccb', '#5a4038', '#000000',
].map(onalti);

export const KUTU = { alt: [-8.7, -9.5, -14.7], ust: [8.7, 15.1, 7.9] };

// Çokgeni yarım uzayla kırp: n·x <= d kalır
function kirp(c, n, d) {
  const o = [];
  for (let i = 0; i < c.length; i++) {
    const a = c[i];
    const b = c[(i + 1) % c.length];
    const u = ic(n, a) - d;
    const v = ic(n, b) - d;
    if (u <= 0) o.push(a);
    if (u < 0 !== v < 0 && u !== v) o.push(ekle(a, cik(b, a), u / (u - v)));
  }
  return o;
}

export function kesitCokgeni(i, duzlemler, kutu = KUTU) {
  const { n, d } = duzlemler[i];
  const orta = [0, 1, 2].map((e) => (kutu.alt[e] + kutu.ust[e]) / 2);
  const m = ekle(orta, n, d - ic(n, orta));
  const a = bir(capraz(n, Math.abs(n[1]) < 0.8 ? [0, 1, 0] : [0, 0, 1]));
  const b = capraz(n, a);
  let c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => ekle(ekle(m, a, x * 40), b, y * 40));
  for (let e = 0; e < 3; e++) {
    const y = [0, 0, 0];
    y[e] = 1;
    c = kirp(c, y, kutu.ust[e]);
    c = kirp(c, olc(y, -1), -kutu.alt[e]);
  }
  duzlemler.forEach((q, j) => {
    if (j !== i) c = kirp(c, q.n, q.d);
  });
  return c.length > 2 ? c : null;
}

export class Sahne {
  constructor(tuval) {
    this.tuval = tuval;
    const gl = tuval.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('WebGL2 yok');
    this.gl = gl;
    this.yuzer = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
    gl.getExtension('OES_texture_float_linear');
    this.kafatasiP = this._program(G.KAFATASI_V, G.KAFATASI_F);
    this.kesitP = this._program(G.KESIT_V, G.KESIT_F);
    this.cizgiP = this._program(G.CIZGI_V, G.CIZGI_F);
    this.esikP = this._program(G.TAM_V, G.ESIK_F);
    this.kucultP = this._program(G.TAM_V, G.KUCULT_F);
    this.buyutP = this._program(G.TAM_V, G.BUYUT_F);
    this.sonP = this._program(G.TAM_V, G.SON_F);
    this.bosVao = gl.createVertexArray();
    // kesit çokgeni
    this.kesitVao = gl.createVertexArray();
    this.kesitB = gl.createBuffer();
    gl.bindVertexArray(this.kesitVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.kesitB);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    // çizgiler: örneklemeli dörtgen
    this.cizgiVao = gl.createVertexArray();
    gl.bindVertexArray(this.cizgiVao);
    const kose = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, kose);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.cizgiB = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.cizgiB);
    [[1, 3, 0], [2, 3, 12], [3, 4, 24], [4, 2, 40]].forEach(([y, n, o]) => {
      gl.enableVertexAttribArray(y);
      gl.vertexAttribPointer(y, n, gl.FLOAT, false, 48, o);
      gl.vertexAttribDivisor(y, 1);
    });
    gl.bindVertexArray(null);
    this.kareler = new Map(); // video kareleri: no -> doku
    this.bosKare = this._doku(gl.RGBA8, 1, 1);
    this.kare = null;
    this.W = this.H = 0;
  }

  _program(v, f) {
    const gl = this.gl;
    const p = gl.createProgram();
    const g = [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].map(([t, k]) => {
      const s = gl.createShader(t);
      gl.shaderSource(s, k);
      gl.compileShader(s);
      gl.attachShader(p, s);
      return s;
    });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(g.map((s) => gl.getShaderInfoLog(s)).join('\n') + gl.getProgramInfoLog(p));
    const u = {};
    const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) {
      const ad = gl.getActiveUniform(p, i).name.replace(/\[0\]$/, '');
      u[ad] = gl.getUniformLocation(p, ad);
    }
    return { p, u };
  }

  _doku(ic, w, h) {
    const gl = this.gl;
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, 1, ic, w, h);
    for (const e of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, e, gl.CLAMP_TO_EDGE);
    for (const e of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, e, gl.LINEAR);
    return t;
  }

  _hedef(w, h) {
    const gl = this.gl;
    const t = this._doku(this.yuzer ? gl.RGBA16F : gl.RGBA8, w, h);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    return { t, f, w, h };
  }

  kafaKoy(kafa) {
    const gl = this.gl;
    this.kafa = kafa;
    this.agVao = gl.createVertexArray();
    gl.bindVertexArray(this.agVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, kafa.ag.veri, gl.STATIC_DRAW);
    for (let i = 0; i < 5; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0);
    gl.vertexAttribPointer(1, 3, gl.BYTE, true, 20, 12);
    gl.vertexAttribPointer(2, 1, gl.BYTE, true, 20, 16);
    gl.vertexAttribPointer(3, 1, gl.UNSIGNED_BYTE, true, 20, 17);
    gl.vertexAttribPointer(4, 1, gl.UNSIGNED_BYTE, false, 20, 18);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, kafa.ag.F, gl.STATIC_DRAW);
    this.ucgen = kafa.ag.F.length;
    kafa.ag = null;
    gl.bindVertexArray(null);
  }

  // W, H: css pikseli; k: çizim çözünürlüğü çarpanı
  boyut(W, H, k) {
    const gl = this.gl;
    const w = Math.max(2, Math.round(W * k));
    const h = Math.max(2, Math.round(H * k));
    if (w === this.W && h === this.H) return;
    this.W = w;
    this.H = h;
    this.k = k;
    this.tuval.width = w;
    this.tuval.height = h;
    for (const o of this.hedefler || []) {
      gl.deleteTexture(o.t);
      gl.deleteFramebuffer(o.f);
    }
    if (this.coklu) {
      gl.deleteRenderbuffer(this.coklu.r);
      gl.deleteRenderbuffer(this.coklu.z);
      gl.deleteFramebuffer(this.coklu.f);
    }
    this.ust = this._hedef(w, h);
    this.zincir = [];
    let a = w;
    let b = h;
    for (let i = 0; i < 6 && Math.min(a, b) > 12; i++) {
      a = Math.max(2, a >> 1);
      b = Math.max(2, b >> 1);
      this.zincir.push(this._hedef(a, b));
    }
    this.hedefler = [this.ust, ...this.zincir];
    const ic_ = this.yuzer ? gl.RGBA16F : gl.RGBA8;
    const orn = gl.getInternalformatParameter(gl.RENDERBUFFER, ic_, gl.SAMPLES);
    const s = Math.min(4, orn?.length ? orn[0] : 0);
    const r = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, r);
    gl.renderbufferStorageMultisample(gl.RENDERBUFFER, s, ic_, w, h);
    const z = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, z);
    gl.renderbufferStorageMultisample(gl.RENDERBUFFER, s, gl.DEPTH_COMPONENT24, w, h);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, r);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, z);
    this.coklu = { r, z, f };
  }

  // Video karesini numarasıyla sakla; takip sonucu gelince aynı kare gösterilir.
  kareYukle(kaynak, no) {
    const gl = this.gl;
    let t = this.kareler.get(no);
    if (!t && this.kareler.size > 3) {
      for (const [k, v] of this.kareler) {
        if (v === this.kare) continue;
        t = v;
        this.kareler.delete(k);
        break;
      }
    }
    if (!t) {
      t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      for (const e of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, e, gl.CLAMP_TO_EDGE);
      for (const e of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, e, gl.LINEAR);
    }
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, kaynak);
    this.kareler.set(no, t);
    if (!this.kare) this.kare = t;
  }
  kareSec(no) {
    const t = this.kareler.get(no);
    if (t) this.kare = t;
  }
  kareBirak() {
    for (const t of this.kareler.values()) this.gl.deleteTexture(t);
    this.kareler.clear();
    this.kare = null;
  }

  _cizgiCiz(liste, P) {
    if (!liste?.length) return;
    const gl = this.gl;
    const { p, u } = this.cizgiP;
    const d = new Float32Array(liste.length * 12);
    liste.forEach((c, i) => {
      d.set(c.a, i * 12);
      d.set(c.b, i * 12 + 3);
      d.set(c.r, i * 12 + 6);
      d[i * 12 + 10] = (c.w ?? 1) * this.k;
      d[i * 12 + 11] = (c.p ?? 0) * this.k;
    });
    gl.useProgram(p);
    gl.uniformMatrix4fv(u.uP, false, P);
    gl.uniform2f(u.uE, this.W, this.H);
    gl.bindVertexArray(this.cizgiVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.cizgiB);
    gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, liste.length);
  }

  _duzlemKoy(u, duzlemler) {
    const gl = this.gl;
    gl.uniform1i(u.uDs, duzlemler.length);
    if (duzlemler.length) gl.uniform4fv(u.uD, new Float32Array(duzlemler.flatMap((q) => [...q.n, q.d])));
  }

  // d: { kam, kafalar: [{ durus, duzlemler, opak, duman, guc }], gor, gor0, gec, arka, on, varlik, karar, parla, flas, t }
  ciz(d) {
    const gl = this.gl;
    const P = d.kam.matris();
    gl.viewport(0, 0, this.W, this.H);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.coklu.f);
    gl.disable(gl.SCISSOR_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.depthMask(true);
    gl.clearDepth(1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    this._cizgiCiz(d.arka, P);
    if (this.kafa) for (const k of d.kafalar || []) if (k.opak > 0.003) this._kafaCiz(k, d, P);
    gl.disable(gl.DEPTH_TEST);
    this._cizgiCiz(d.on, P);
    // çok örnekli tampon -> doku
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.coklu.f);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.ust.f);
    gl.blitFramebuffer(0, 0, this.W, this.H, 0, 0, this.W, this.H, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    // parlama
    gl.bindVertexArray(this.bosVao);
    gl.disable(gl.BLEND);
    let once = this.ust;
    this.zincir.forEach((h, i) => {
      const { p, u } = i ? this.kucultP : this.esikP;
      gl.useProgram(p);
      this._bagla(0, once.t, u.t);
      gl.uniform2f(u.px, 1 / once.w, 1 / once.h);
      this._tam(h);
      once = h;
    });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.useProgram(this.buyutP.p);
    for (let i = this.zincir.length - 1; i > 0; i--) {
      const h = this.zincir[i];
      this._bagla(0, h.t, this.buyutP.u.t);
      gl.uniform2f(this.buyutP.u.px, 0.5 / h.w, 0.5 / h.h);
      gl.uniform1f(this.buyutP.u.k, i > 3 ? 0.62 : 0.78);
      this._tam(this.zincir[i - 1]);
    }
    gl.disable(gl.BLEND);
    // ekrana
    const { p, u } = this.sonP;
    gl.useProgram(p);
    this._bagla(0, this.kare || this.bosKare, u.tV);
    this._bagla(1, this.ust.t, u.tO);
    this._bagla(2, this.zincir[0].t, u.tB);
    gl.uniform1f(u.uVar, this.kare ? (d.varlik ?? 1) : 0);
    gl.uniform1f(u.uKarar, d.karar ?? 0.56);
    gl.uniform1f(u.uZ, d.t % 100);
    gl.uniform1f(u.uParla, d.parla ?? 0.3);
    gl.uniform1f(u.uFlas, d.flas ?? 0);
    gl.uniform2f(u.uE, this.W, this.H);
    gl.uniform4f(u.uYer, 1 / d.kam.kx, 1 / d.kam.ky, 0, 0);
    gl.uniform1f(u.uAyna, d.kam.ayna ? 1 : 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.W, this.H);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  _bagla(i, t, yer, tur = this.gl.TEXTURE_2D) {
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(tur, t);
    gl.uniform1i(yer, i);
  }
  _tam(h) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, h.f);
    gl.viewport(0, 0, h.w, h.h);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  _kafaCiz(k, d, P) {
    const gl = this.gl;
    const M = k.durus.matris();
    const dz = k.duzlemler;
    const goz = k.durus.geri([0, 0, 0]);
    const onde = dz.map((q) => ic(q.n, goz) > q.d); // kamera atılan tarafta: kesit yüzü bize bakar
    dz.forEach((_, i) => !onde[i] && this._kesitCiz(i, k, d, P, M));
    // kafatası
    const { p, u } = this.kafatasiP;
    gl.useProgram(p);
    gl.uniformMatrix4fv(u.uP, false, P);
    gl.uniformMatrix4fv(u.uM, false, M);
    gl.uniformMatrix3fv(u.uN, false, k.durus.normalMatris());
    gl.uniform1f(u.uZ, d.t % 600);
    gl.uniform1f(u.uGuc, k.guc ?? 1);
    gl.uniform1f(u.uDuman, 0);
    this._duzlemKoy(u, dz);
    gl.bindVertexArray(this.agVao);
    const as = (n) => {
      gl.uniform1i(u.uAsama, n);
      gl.drawElements(gl.TRIANGLES, this.ucgen, gl.UNSIGNED_INT, 0);
    };
    gl.uniform1f(u.uOpak, k.opak);
    gl.depthMask(false);
    gl.disable(gl.DEPTH_TEST);
    as(1);
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.depthFunc(gl.LESS);
    gl.colorMask(false, false, false, false);
    as(0);
    gl.colorMask(true, true, true, true);
    gl.depthMask(false);
    gl.depthFunc(gl.LEQUAL);
    as(2);
    gl.disable(gl.DEPTH_TEST);
    // duman kesitten önce çizilir: atılan parça bize yakın olsa da kesit yüzü temiz kalsın
    if (dz.length && k.duman > 0.01) {
      gl.uniform1f(u.uOpak, k.opak * k.duman);
      gl.uniform1f(u.uDuman, 1);
      as(3);
    }
    dz.forEach((_, i) => onde[i] && this._kesitCiz(i, k, d, P, M));
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
  }

  _kesitCiz(i, k, d, P, M) {
    const c = kesitCokgeni(i, k.duzlemler);
    if (!c) return;
    const gl = this.gl;
    const { p, u } = this.kesitP;
    const f = this.kafa;
    gl.useProgram(p);
    gl.uniformMatrix4fv(u.uP, false, P);
    gl.uniformMatrix4fv(u.uM, false, M);
    this._duzlemKoy(u, k.duzlemler);
    this._bagla(0, f.gri, u.tG, gl.TEXTURE_3D);
    this._bagla(1, f.renk, u.tR, gl.TEXTURE_3D);
    this._bagla(2, f.bolge, u.tB, gl.TEXTURE_3D);
    this._bagla(3, f.yumusak, u.tM, gl.TEXTURE_3D);
    gl.uniform3fv(u.uAlt, f.alt);
    gl.uniform3fv(u.uOlcu, f.olcu);
    gl.uniform3iv(u.uIzg, f.izgara);
    gl.uniform3fv(u.uRenk, BOLGE_RENK.flat());
    gl.uniform1i(u.uGor, d.gor);
    gl.uniform1i(u.uGor0, d.gor0 ?? d.gor);
    gl.uniform1f(u.uGec, d.gec ?? 1);
    gl.uniform1f(u.uZ, d.t % 600);
    gl.uniform1f(u.uOpak, k.opak * (k.duzlemler[i].opak ?? 1));
    gl.bindVertexArray(this.kesitVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.kesitB);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(c.flat()), gl.DYNAMIC_DRAW);
    gl.disable(gl.DEPTH_TEST);
    gl.drawArrays(gl.TRIANGLE_FAN, 0, c.length);
  }
}
