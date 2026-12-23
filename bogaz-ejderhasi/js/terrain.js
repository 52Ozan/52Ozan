/* Arazi: gerçek yükseklik + uydu dokusu, rıhtım şeridi, ağaçlar */
(() => {
  const B = BGZ, T = THREE, { clamp, lerp } = B;
  const pixels = im => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0); return g.getImageData(0, 0, im.width, im.height).data; };
  const N = 32;                                            // parça başına hücre
  B.Terrain = class {
    async load() {
      const M = B.map, nx = this.nx = M.nx, nz = this.nz = M.nz, n = nx * nz; this.c = M.cell; this.ox = -M.W / 2; this.oz = -M.H / 2;
      const [a, t, s] = await Promise.all([B.loadImage(M.png), B.loadImage(M.tree), B.loadImage(B.satJPG)]); let p = pixels(a);
      this.h = new Float32Array(n); this.sd = new Float32Array(n); this.tree = new Uint8Array(n); const sd8 = new Uint8Array(n);
      for (let i = 0; i < n; i++) { this.h[i] = (p[i * 4] * 256 + p[i * 4 + 1]) / 10 - 50; sd8[i] = p[i * 4 + 2]; this.sd[i] = (sd8[i] - 128) * 3; }
      p = pixels(t); for (let i = 0; i < n; i++) this.tree[i] = p[i * 4];
      this.sdTex = new T.DataTexture(sd8, nx, nz, T.RedFormat); this.sdTex.unpackAlignment = 1; this.sdTex.minFilter = this.sdTex.magFilter = T.LinearFilter; this.sdTex.needsUpdate = true;
      this.sat = new T.Texture(s); this.sat.colorSpace = T.SRGBColorSpace; this.sat.flipY = false; this.sat.anisotropy = 8; this.sat.generateMipmaps = true; this.sat.minFilter = T.LinearMipmapLinearFilter; this.sat.needsUpdate = true; M.png = M.tree = B.satJPG = null;
    }
    samp(A, x, z) { let u = clamp((x - this.ox) / this.c, 0, this.nx - 1.001), v = clamp((z - this.oz) / this.c, 0, this.nz - 1.001); const i = u | 0, j = v | 0, k = j * this.nx + i; u -= i; v -= j; return (A[k] * (1 - u) + A[k + 1] * u) * (1 - v) + (A[k + this.nx] * (1 - u) + A[k + this.nx + 1] * u) * v; }
    raw(x, z) { return this.samp(this.h, x, z); }
    dist(x, z) { return this.samp(this.sd, x, z); }
    height(x, z) { const h = this.raw(x, z), d = this.dist(x, z); return d > 1 ? Math.max(h, 1.6) : h; }   // rıhtım dâhil zemin
    normal(x, z, o) { const e = 12; return o.set(this.height(x - e, z) - this.height(x + e, z), 2 * e, this.height(x, z - e) - this.height(x, z + e)).normalize(); }
    index(s) {
      const m = N / s + 1, I = [], g = (i, j) => j * m + i; for (let j = 0; j < m - 1; j++) for (let i = 0; i < m - 1; i++) I.push(g(i, j), g(i, j + 1), g(i + 1, j), g(i + 1, j), g(i, j + 1), g(i + 1, j + 1));
      const q = m * m, sk = (a, b, c, d) => I.push(a, c, b, b, c, d, a, b, c, b, d, c); for (let i = 0; i < m - 1; i++) { sk(g(i, 0), g(i + 1, 0), q + i, q + i + 1); sk(g(i, m - 1), g(i + 1, m - 1), q + m + i, q + m + i + 1); sk(g(0, i), g(0, i + 1), q + 2 * m + i, q + 2 * m + i + 1); sk(g(m - 1, i), g(m - 1, i + 1), q + 3 * m + i, q + 3 * m + i + 1); }
      return new T.BufferAttribute(new Uint16Array(I), 1);
    }
    geo(ci, cj, s) {
      const m = N / s + 1, nv = m * m + 4 * m, P = new Float32Array(nv * 3), Q = new Int8Array(nv * 3), nx = this.nx, H = this.h, c = this.c; let o = 0;
      const put = (i, j, dy) => { const a = clamp(ci * N + i * s, 0, nx - 1), b = clamp(cj * N + j * s, 0, this.nz - 1), k = b * nx + a; P[o * 3] = this.ox + a * c; P[o * 3 + 1] = H[k] - dy; P[o * 3 + 2] = this.oz + b * c;
        const l = H[b * nx + Math.max(a - s, 0)], r = H[b * nx + Math.min(a + s, nx - 1)], u = H[Math.max(b - s, 0) * nx + a], d = H[Math.min(b + s, this.nz - 1) * nx + a]; let X = Math.max(l, -1) - Math.max(r, -1), Y = 2 * c * s, Z = Math.max(u, -1) - Math.max(d, -1); const q = 127 / Math.hypot(X, Y, Z); Q[o * 3] = X * q; Q[o * 3 + 1] = Y * q; Q[o * 3 + 2] = Z * q; o++; };
      for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) put(i, j, 0); const D = 14 * s; for (let i = 0; i < m; i++) put(i, 0, D); for (let i = 0; i < m; i++) put(i, m - 1, D); for (let i = 0; i < m; i++) put(0, i, D); for (let i = 0; i < m; i++) put(m - 1, i, D);
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('normal', new T.BufferAttribute(Q, 3, true)); g.setIndex(this.idx[s] || (this.idx[s] = this.index(s))); g.computeBoundingSphere(); return g;
    }
    build(scene, q) {
      this.idx = {}; this.q = q; const G = this.group = new T.Group(); G.matrixWorldAutoUpdate = false; scene.add(G);
      const uni = { uSat: { value: this.sat }, uSd: { value: this.sdTex }, uMap: { value: new T.Vector4(this.ox, this.oz, 1 / B.map.W, 1 / B.map.H) } }; this.uni = uni;
      const fP = `uniform sampler2D uSat,uSd;uniform vec4 uMap;
        vec3 ground(vec3 p,out float gr){vec3 s=texture2D(uSat,(p.xz-uMap.xy)*uMap.zw).rgb;gr=smoothstep(.0,.055,s.g-max(s.r,s.b)*.98);float px=length(fwidth(p.xz));
          float n1=fbm2(p.xz*.021),n2=fbm2(p.xz*.16+9.),n3=px<1.2?vn(p.xz*1.9):.5;float k=mix(1.,.62+.76*mix(n2,n3,.35),smoothstep(26.,3.,px));s*=k*(.86+.28*n1);float sd=(texture2D(uSd,(p.xz-uMap.xy)*uMap.zw*vec2(1120./1121.,1344./1345.)+vec2(.5/1121.,.5/1345.)).r*255.-128.)*3.;s=mix(s,max(s,mix(vec3(.25,.235,.205),vec3(.12,.15,.065),smoothstep(.45,.6,n1))*(.75+.5*n2)),smoothstep(75.,22.,sd));
          float lm=dot(s,vec3(.3,.55,.15));s=mix(mix(s,lm*vec3(1.02,1.,.95),.62),s,gr);return s*mix(vec3(.86,.85,.84),vec3(.60,.64,.52),gr);}
        vec3 lamps(vec3 p,float gr){float px=length(fwidth(p.xz));vec2 q=p.xz/26.-.5;vec2 i0=floor(q);float s=0.;if(px<30.){for(int k=0;k<4;k++){vec2 i=i0+vec2(float(k&1),float(k>>1));vec2 o=i+vec2(h21(i),h21(i+5.))*.44-.22;float d=length(q-o)*26.;s+=step(.30,h21(i+9.))*(exp(-d*d/64.)*1.3+exp(-d*d/2.5)*4.)*smoothstep(20.,12.,d);}}s=mix(s,.36,smoothstep(9.,30.,px));return vec3(1.,.56,.22)*s*(1.-gr)*uNight*.050;}`;
      this.mat = B.patch(new T.MeshLambertMaterial(), { key: 'terrain', uniforms: uni, fPars: fP, fColor: 'float gr;diffuseColor.rgb=ground(vWP,gr);float slope=1.-normalize(vNormal).y*0.;', fEmissive: 'totalEmissiveRadiance+=lamps(vWP,gr);' });
      this.shoreMat = B.patch(new T.MeshLambertMaterial({ side: T.DoubleSide }), { key: 'shore', uniforms: uni, vPars: 'attribute float aE;varying float vE;', vBegin: 'vE=aE;', fPars: fP + 'varying float vE;', fColor: `float gr;vec3 gc=ground(vWP,gr);float jn=max(smoothstep(.46,.49,abs(fract(vWP.x*.31+vWP.z*.09)-.5)),smoothstep(.46,.49,abs(fract(vWP.z*.31-vWP.x*.09)-.5)));vec3 st=vec3(.30,.285,.26)*(.7+.5*fbm2(vWP.xz*.8))*(1.-.35*jn);
          float dd=vE*40.;vec3 wl=vec3(.17,.16,.145)*(.55+.8*fbm2(vec2(vWP.x+vWP.z,vWP.y*3.)*.9));wl*=mix(vec3(.28,.40,.26),vec3(1.),smoothstep(.1,.7,vWP.y));diffuseColor.rgb=vE<0.?wl:mix(st,gc,smoothstep(7.,12.,dd));`, fEmissive: 'if(vE>=0.){float al=vWP.x*.71+vWP.z*.71;totalEmissiveRadiance+=lamps(vWP,gr*.5)*1.3;}' });
      this.cx = Math.ceil((this.nx - 1) / N); this.cz = Math.ceil((this.nz - 1) / N); this.chunks = [];
      for (let j = 0; j < this.cz; j++) for (let i = 0; i < this.cx; i++) {
        let mx = -99; for (let b = j * N; b <= Math.min((j + 1) * N, this.nz - 1); b += 2) for (let a = i * N; a <= Math.min((i + 1) * N, this.nx - 1); a += 2) mx = Math.max(mx, this.h[b * this.nx + a]); if (mx < 0) continue;
        const m = new T.Mesh(this.geo(i, j, 2), this.mat); m.matrixAutoUpdate = false; m.receiveShadow = true; m.castShadow = false; G.add(m); this.chunks.push({ i, j, m, g: { 2: m.geometry }, s: 2, x: this.ox + (i + .5) * N * this.c, z: this.oz + (j + .5) * N * this.c });
      }
      this.shore(G); G.updateMatrixWorld(true); this.trees(scene);
    }
    shore(G) {
      const raw = B.bytes(B.map.coast), u = new Uint16Array(raw.buffer), P = [], E = [], Nn = [], hw = B.map.W / 2, hh = B.map.H / 2; this.coastXZ = []; let o = 0; const Y = 1.62; let I = []; const cells = new Map();
      const flush = (k, d) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(d.P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(d.N, 3)); g.setAttribute('aE', new T.Float32BufferAttribute(d.E, 1)); g.computeBoundingSphere(); const m = new T.Mesh(g, this.shoreMat); m.matrixAutoUpdate = false; m.receiveShadow = true; G.add(m); };
      for (const n of B.map.coastLen) {
        const q = []; for (let i = 0; i < n; i++) q.push([0, 1, 2, 3].map(k => u[(o + i) * 4 + k] / 1.9 - (k & 1 ? hh : hw))); o += n;
        for (let i = 0; i < n - 1; i++) {
          const a = q[i], b = q[i + 1]; if (Math.hypot(a[0] - b[0], a[1] - b[1]) > 1500) continue; const key = Math.floor(a[0] / 1600) + ',' + Math.floor(a[1] / 1600); let d = cells.get(key); if (!d) cells.set(key, d = { P: [], N: [], E: [] });
          const da = Math.min(1, Math.hypot(a[2] - a[0], a[3] - a[1]) / 40), db = Math.min(1, Math.hypot(b[2] - b[0], b[3] - b[1]) / 40); let nx = -(b[1] - a[1]), nz = b[0] - a[0]; const l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l; if (nx * (a[2] - a[0]) + nz * (a[3] - a[1]) > 0) { nx = -nx; nz = -nz; }
          const V = (x, y, z, X, Yy, Z, e) => { d.P.push(x, y, z); d.N.push(X, Yy, Z); d.E.push(e); }, top = (p, r, e) => V(p, Y, r, 0, 1, 0, e);
          top(a[0], a[1], 0); top(b[0], b[1], 0); top(a[2], a[3], da); top(a[2], a[3], da); top(b[0], b[1], 0); top(b[2], b[3], db);
          const w = (p, y) => V(p[0], y, p[1], nx, 0, nz, -1); w(a, Y); w(a, -5); w(b, Y); w(b, Y); w(a, -5); w(b, -5);
          if (l < 400) this.coastXZ.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, nx, nz, l]);
        }
      }
      cells.forEach((d, k) => flush(k, d));
    }
    /* ---- ağaçlar: 200 m'lik öbekler, uzaklığa göre iki ayrıntı ---- */
    trees(scene) {
      const crown = (d, seed) => { /* birkaç yapraklı kümeden oluşan taç */
        const g = new T.IcosahedronGeometry(1, d), p = g.attributes.position, r = B.rng(seed), off = {}, D = Array.from({ length: 9 }, (_, i) => { const y = 1 - 1.7 * (i + .5) / 9, a = i * 2.4 + r(), s = Math.sqrt(1 - y * y); return [Math.cos(a) * s, y, Math.sin(a) * s, .85 + .3 * r()]; }), n = new Float32Array(p.count * 3);
        for (let i = 0; i < p.count; i++) { const v = [p.getX(i), p.getY(i), p.getZ(i)], k = v.map(q => q.toFixed(2)).join(); let b = D[0], m = -1; for (const e of D) { const q = (v[0] * e[0] + v[1] * e[1] + v[2] * e[2]) * e[3]; if (q > m) { m = q; b = e; } } const s = (.60 + .50 * Math.pow(Math.max(0, m), 3)) * (off[k] || (off[k] = .93 + .14 * r())); const X = v[0] * s, Y = v[1] * s, Z = v[2] * s; p.setXYZ(i, X, Y, Z); const a = X - b[0] * .42, c = Y - b[1] * .42, e = Z - b[2] * .42, l = Math.hypot(a, c, e) || 1; n[i * 3] = a / l; n[i * 3 + 1] = c / l; n[i * 3 + 2] = e / l; } g.setAttribute('normal', new T.BufferAttribute(n, 3)); g.deleteAttribute('uv'); return g; };
      this.tg = [crown(this.q.low ? 1 : 2, 3), crown(1, 5)]; this.tm = new Map(); this.tGroup = new T.Group(); this.tGroup.matrixWorldAutoUpdate = false; scene.add(this.tGroup);
      const vP = 'attribute vec4 aT;attribute vec2 aK;varying vec3 vTC;varying float vTy;uniform float uTime;', vB = `{float cy=step(.88,aK.x)*step(aK.y,.5);float r=aT.w;vec3 q=transformed;float w=mix(1.,.34,cy),hh=mix(1.05,2.3,cy);float ca=cos(aK.x*50.),sa=sin(aK.x*50.);q.xz=mat2(ca,-sa,sa,ca)*q.xz;q*=vec3(w,hh*.86,w)*r;q.y+=r*hh*.95;q.xz+=.03*r*sin(uTime*1.3+aT.x*.3+aT.z*.2)*q.y*.12;transformed=q+aT.xyz;vTy=position.y*.5+.5;
          vec3 g=mix(vec3(.030,.058,.017),vec3(.075,.105,.028),fract(aK.x*17.));g=mix(g,vec3(.014,.034,.015),cy);g=mix(g,vec3(.34,.085,.19),step(1.5,aK.y));g=mix(g,vec3(.022,.046,.022),step(.70,fract(aK.x*31.))*(1.-step(1.5,aK.y)));vTC=g;}`;
      this.treeMat = B.patch(new T.MeshLambertMaterial(), { key: 'tree', vPars: vP, vBegin: vB, fPars: 'varying vec3 vTC;varying float vTy;', fColor: 'float ln=vn(vWP.xz*1.7+vWP.y*2.3)*.6+vn(vWP.zy*3.9+vWP.x)*.4;{float px=length(fwidth(vWP));float fc=abs(dot(normalize(vNormal),normalize(vViewPosition)));float lf=vn(vWP.xy*3.1+vWP.z)*.55+vn(vWP.zy*5.7+vWP.x*2.)*.45;if(px<.6&&fc<lf*.95-.12)discard;}diffuseColor.rgb=vTC*(.45+1.1*ln)*mix(.42,1.15,vTy);', fNormal: 'normal=normalize(normal+.55*(vec3(vn(vWP.xy*2.1),vn(vWP.yz*2.1+5.),vn(vWP.zx*2.1+9.))-.5));' });
      const dm = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }); dm.onBeforeCompile = s => { s.uniforms.uTime = B.U.uTime; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + vP).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + vB); }; dm.customProgramCacheKey = () => 'tree-d'; this.treeDepth = dm;
    }
    treeCell(i, j) {
      const S = 200, st = 9.5, r = B.rng(i * 73856093 ^ j * 19349663), A = [], K = [], n = Math.floor(S / st); let mxh = 0;
      for (let b = 0; b < n; b++) for (let a = 0; a < n; a++) { const x = i * S + (a + r()) * st, z = j * S + (b + r()) * st, p = r(), q = r(), s = r(); const t = this.samp(this.tree, x, z) / 248; if (p > t * .92) continue; const d = this.dist(x, z), h = this.height(x, z); if (d < 6) continue; if (h > mxh) mxh = h; const erg = d < 700 && q > .955 && t < .8; A.push(x, h - .4, z, (erg ? 2.3 : 3.0) + 2.6 * s * s + 1.4 * t); K.push(q, erg ? 2 : t > .75 ? 1 : 0); }
      if (!A.length) return null; const mk = g => { const ig = new T.InstancedBufferGeometry(); ig.index = g.index; ig.setAttribute('position', g.attributes.position); ig.setAttribute('normal', g.attributes.normal); ig.setAttribute('aT', at); ig.setAttribute('aK', ak); ig.instanceCount = A.length / 4; ig.boundingSphere = new T.Sphere(new T.Vector3((i + .5) * S, mxh * .6, (j + .5) * S), 150 + mxh * .5); return ig; };
      const at = new T.InstancedBufferAttribute(new Float32Array(A), 4), ak = new T.InstancedBufferAttribute(new Float32Array(K), 2); const g = [mk(this.tg[0]), mk(this.tg[1])], m = new T.Mesh(g[1], this.treeMat); m.matrixAutoUpdate = false; m.receiveShadow = true; m.customDepthMaterial = this.treeDepth; this.tGroup.add(m); return { g, m };
    }
    update(p) {
      /* arazi ayrıntı seviyesi: kare başına birkaç parça */
      const q = this.q; let budget = 3; for (const k of this.chunks) { const d = Math.max(0, Math.hypot(k.x - p.x, k.z - p.z) - 560), s = d < q.terr0 ? 1 : d < q.terr1 ? 2 : 4; if (s !== k.s) { if (!k.g[s]) { if (!budget) continue; budget--; k.g[s] = this.geo(k.i, k.j, s); } k.m.geometry = k.g[s]; k.s = s; } if (k.g[1] && d > q.terr0 * 2.2) { k.g[1].dispose(); delete k.g[1]; } }
      if (this.last && Math.hypot(this.last.x - p.x, this.last.z - p.z) < 40 && !this.pend) return; this.last = { x: p.x, z: p.z };
      const S = 200, R = q.tree, ci = Math.floor(p.x / S), cj = Math.floor(p.z / S), k = Math.ceil(R / S); const T0 = performance.now(), lim = this.burst ? 90 : 3.2; this.burst = false; this.pend = false; for (const [, v] of this.tm) if (v) v.keep = false;
      const L = []; for (let j = -k; j <= k; j++) for (let i = -k; i <= k; i++) { const d = Math.hypot((ci + i + .5) * S - p.x, (cj + j + .5) * S - p.z); if (d < R + 60) L.push([d, ci + i, cj + j]); } L.sort((a, b) => a[0] - b[0]);
      for (const [d, i, j] of L) { const key = i + ',' + j; let v = this.tm.get(key); if (v === undefined) { if (performance.now() - T0 > lim) { this.pend = true; continue; } v = this.treeCell(i, j); this.tm.set(key, v); } if (v) { v.keep = true; v.m.visible = true; v.m.geometry = v.g[d < q.tree0 ? 0 : 1]; v.m.castShadow = d < 420; } }
      for (const [key, v] of this.tm) if (v ? !v.keep : false) { v.m.visible = false; if (this.tm.size > 900) { this.tGroup.remove(v.m); v.g.forEach(g => g.dispose()); this.tm.delete(key); } }
    }
  };
})();
