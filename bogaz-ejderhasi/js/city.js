/* Şehir: 438 bin gerçek bina ayak izi, 500 m'lik parçalarda örneklenerek çizilir */
(() => {
  const B = BGZ, T = THREE;
  const VP = `attribute vec4 aA;attribute vec4 aB;attribute float aP;varying vec4 vF;varying vec3 vS;varying vec2 vDim;`;
  /* aP: 0 duvar, 1 saçak, 2 mahya */
  const VB = `float bty=floor(aB.w/64.+.001);float bto=(aB.w-bty*64.)/63.;float bl=aB.x*.5,bw=aB.y*.5,ban=aB.z*.01227185,bh=aA.w;float hip=step(bty,2.5)*(1.-step(.5,abs(bty-1.)));
    float roofH=hip*min(bw*.30,3.6);vec3 q=position;float over=hip*.45;float ed=step(.5,aP);
    vec2 sz=vec2(bl,bw)+ed*(1.-step(1.5,aP))*over*2.;if(aP>1.5){sz=vec2(max(bl-bw,0.)*hip+(1.-hip)*bl,(1.-hip)*bw);}
    vec2 lo=q.xz*sz;float yy=aP<.5?mix(-7.,bh,q.y):aP<1.5?bh:bh+roofH;float cb=cos(ban),sb=sin(ban);
    transformed=vec3(aA.x+lo.x*cb-lo.y*sb,aA.y+yy,aA.z+lo.x*sb+lo.y*cb);`;
  const VN = `{float bty=floor(aB.w/64.+.001);float hip=step(bty,2.5)*(1.-step(.5,abs(bty-1.)));float ban=aB.z*.01227185;vec3 n=normal;if(aP>.5){n=hip>.5?normalize(vec3(n.x,1.55,n.z)):vec3(0.,1.,0.);}float cb=cos(ban),sb=sin(ban);objectNormal=vec3(n.x*cb-n.z*sb,n.y,n.x*sb+n.z*cb);}`;
  const geo = hi => {
    const P = [], N = [], A = [], I = []; const v = (x, y, z, n, a) => (P.push(x, y, z), N.push(...n), A.push(a), P.length / 3 - 1), quad = (a, b, c, d) => I.push(a, b, c, a, c, d);
    for (const [n, a, b] of [[[0, 0, 1], [-.5, .5], [.5, .5]], [[0, 0, -1], [.5, -.5], [-.5, -.5]], [[1, 0, 0], [.5, .5], [.5, -.5]], [[-1, 0, 0], [-.5, -.5], [-.5, .5]]]) quad(v(a[0], 0, a[1], n, 0), v(b[0], 0, b[1], n, 0), v(b[0], 1, b[1], n, 0), v(a[0], 1, a[1], n, 0));
    for (const [n, a, b] of [[[0, 0, 1], [-.5, .5], [.5, .5]], [[0, 0, -1], [.5, -.5], [-.5, -.5]], [[1, 0, 0], [.5, .5], [.5, -.5]], [[-1, 0, 0], [-.5, -.5], [-.5, .5]]]) quad(v(a[0], 1, a[1], n, 1), v(b[0], 1, b[1], n, 1), v(b[0], 1, b[1], n, 2), v(a[0], 1, a[1], n, 2));
    if (hi) quad(v(-.5, 1, .5, [0, 1, 0], 2), v(.5, 1, .5, [0, 1, 0], 2), v(.5, 1, -.5, [0, 1, 0], 2), v(-.5, 1, -.5, [0, 1, 0], 2));
    return { P: new T.Float32BufferAttribute(P, 3), N: new T.Float32BufferAttribute(N, 3), A: new T.Float32BufferAttribute(A, 1), I: new T.BufferAttribute(new Uint16Array(I), 1) };
  };
  B.City = class {
    constructor(scene, ter, q) {
      this.q = q; this.ter = ter; const D = B.bld, n = D.n, raw = B.bytes(D.b64); let o = 0; const X = new Uint16Array(raw.buffer, 0, n); o += n * 2; const Z = new Uint16Array(raw.buffer, o, n); o += n * 2; const L = raw.subarray(o, o += n), W = raw.subarray(o, o += n), An = raw.subarray(o, o += n), H = raw.subarray(o, o += n), Ty = raw.subarray(o, o += n);
      const a = this.a = new Float32Array(n * 4), b = this.b8 = new Uint8Array(n * 4), hw = B.map.W / 2, hh = B.map.H / 2; this.L = L; this.W = W;
      for (let i = 0; i < n; i++) { const x = X[i] / 2.3 - hw, z = Z[i] / 1.9 - hh; a[i * 4] = x; a[i * 4 + 1] = ter.height(x, z); a[i * 4 + 2] = z; a[i * 4 + 3] = H[i] * (H[i] > 48 ? 1 : .94 + .12 * ((i * 7919) % 97) / 97); b[i * 4] = L[i]; b[i * 4 + 1] = W[i]; b[i * 4 + 2] = An[i]; b[i * 4 + 3] = Ty[i]; }
      B.bld.b64 = null; const ia = new T.InstancedInterleavedBuffer(a, 4), ib = new T.InstancedInterleavedBuffer(b, 4);
      this.mat = B.patch(new T.MeshLambertMaterial(), {
        key: 'city', vPars: VP, vNormal: VN, vBegin: VB + `vF=vec4(bty,bto,aP,fract(aA.x*.137+aA.z*.071));vS=vec3(abs(normal.x)>.5?lo.y:lo.x,yy,bh);vDim=vec2(abs(normal.x)>.5?bw:bl,abs(normal.x)>.5?lo.x:lo.y);`,
        fPars: `varying vec4 vF;varying vec3 vS;varying vec2 vDim;
          vec3 wallC(float t,float s,float k){vec3 a=vec3(.56,.49,.385),b=vec3(.62,.585,.51),c=vec3(.56,.40,.25),d=vec3(.47,.28,.20),e=vec3(.36,.38,.375),g=vec3(.50,.47,.30);float r=fract(s*7.31);vec3 w=r<.30?a:r<.52?b:r<.70?c:r<.81?d:r<.90?e:g;if(t>1.5&&t<2.5){float y=fract(s*13.7);w=y<.50?vec3(.80,.78,.73):y<.66?vec3(.36,.085,.055):y<.80?vec3(.66,.56,.37):y<.90?vec3(.42,.52,.54):vec3(.30,.17,.09);}return w*mix(.60,1.04,k);}`,
        fColor: `float ty=vF.x,tn=vF.y,sd=vF.w;bool wall=vF.z<.5&&vF.z>-.1&&vS.y<=vS.z+.01&&vF.z<.01;vec3 em=vec3(0.);float glass=0.;
          float fw=max(fwidth(vS.x),fwidth(vS.y));
          if(wall){float tower=step(2.5,ty);float yal=step(1.5,ty)*(1.-tower);vec3 w=wallC(ty,sd,tn);
            float k1=h11(sd*419.),k2=h11(sd*733.+3.);float fh=mix(2.85+.35*k1,3.6,tower),cw=mix(2.3+1.5*k2,1.55,tower);cw=mix(cw,1.9,yal);float nn=max(1.,floor(vDim.x/cw));cw=vDim.x/nn;vec2 c=vec2(vS.x/cw+.5*nn,vS.y/fh);vec2 id=floor(c),f=fract(c);
            float wx=mix(.19+.12*k1,.44,tower),wy=mix(.23+.08*k2,.42,tower);float aa=clamp(fw/fh*1.2,.01,.5);vec2 d=abs(f-vec2(.5,.54));float win=(1.-smoothstep(wx-aa,wx+aa,d.x))*(1.-smoothstep(wy-aa,wy+aa,d.y));win*=step(0.,vS.y);
            float frame=(1.-smoothstep(wx+.05-aa,wx+.05+aa,d.x))*(1.-smoothstep(wy+.05-aa,wy+.05+aa,d.y))-win;float far=smoothstep(.9,2.6,fw);win=mix(win,.30+.45*tower,far);frame*=1.-far;
            float rnd=h21(id+floor(sd*977.));float balc=(1.-tower)*(1.-yal)*step(.58,h11(id.x+floor(sd*331.)))*(1.-far);float bs=smoothstep(.10,.05,f.y)*balc;
            w*=1.-.10*(1.-far)*smoothstep(.03,.0,abs(f.y-.02));w*=mix(1.,.82+.18*step(.5,fract(vS.y*4.5)),yal*(1.-smoothstep(.05,.3,fw)));w=mix(w,vec3(.80,.78,.74),frame*(.35+.6*yal));w=mix(w,w*.55,bs);
            w*=.86+.22*fbm2(vec2(vS.x*.35+sd*90.,vS.y*.22));w*=1.-tower*far*(.16*step(.62,fract(vS.y/(11.+9.*k1)))+.13*step(.6,fract(vS.x/(5.+6.*k2))))*smoothstep(9.,3.,fw);vec3 gl=mix(vec3(.030,.034,.038),vec3(.045,.075,.095)*(.7+.6*tn),tower);float cur=(1.-tower)*(1.-far)*step(.42,rnd);gl=mix(gl,vec3(.40,.38,.34)*(.55+.45*k1),cur*(rnd>.8?1.:smoothstep(.62,.70,fract(rnd*7.)+.6*d.x/wx)));float mul=(1.-smoothstep(.012,.03+aa,abs(d.x-wx*.02)))*(1.-far)*(1.-tower);win*=1.-.8*mul;glass=win*(1.-.4*cur);diffuseColor.rgb=mix(w,gl,win);
            diffuseColor.rgb*=mix(.52,1.,smoothstep(-1.,7.,vS.y));
            float lit=step(mix(.66,.55,tower),rnd);float lt=mix(lit,.36,far);vec3 lc=mix(vec3(1.,.62,.28),vec3(1.,.86,.66),h11(rnd*91.));em=lc*lt*win*uNight*(.10+.22*fract(rnd*37.))*step(0.,vS.y);
            em+=(1.-gl_FrontFacing_f)*0.+vec3(1.,.55,.22)*uNight*.035*exp(-max(vS.y,0.)*.28);
          }else{bool hipR=ty<.5||(ty>1.5&&ty<2.5);vec2 rp=vWP.xz;
            if(hipR){float far=smoothstep(.12,.6,fw);vec3 r=mix(vec3(.36,.125,.062),vec3(.46,.205,.115),tn);r=mix(r,vec3(.24,.115,.08),smoothstep(.62,1.,fract(sd*5.3)));float tl=.72+.28*sin(vS.x*21.)*(1.-far);r*=mix(tl,.9,far)*(.72+.5*fbm2(rp*.45));diffuseColor.rgb=r;}
            else{vec3 r=mix(vec3(.22,.215,.205),vec3(.50,.485,.46),tn);float cl=step(.80,h21(floor(rp*.42)+floor(sd*77.)))*(1.-smoothstep(.5,2.,fw));r*=(.72+.5*fbm2(rp*.3))*(1.-.35*cl);float eg=smoothstep(.5,.2,vDim.x*.5-abs(vS.x));r=mix(r,r*1.2,eg);diffuseColor.rgb=r;if(ty>2.5)em=vec3(1.,.08,.04)*uNight*.5*step(.985,h21(floor(rp*.2)));}
          }`.replace('(1.-gl_FrontFacing_f)*0.+', ''),
        fEmissive: 'totalEmissiveRadiance+=em;',
        fOut: '{vec3 V=normalize(vWP-cameraPosition);vec3 Nw=normalize((vec4(normal,0.)*viewMatrix).xyz);vec3 R=reflect(V,Nw);float fr=.10+.90*pow(1.-max(dot(-V,Nw),0.),5.);R.y=abs(R.y)*.8+.05;float gs=glass*step(2.5,vF.x);outgoingLight+=skyL(normalize(R))*glass*fr*(.55+.45*gs)+gs*skyL(normalize(R))*.16+glass*uSunCol*pow(max(dot(R,uSunDir),0.),350.)*1.6;}'
      });
      const dm = this.depth = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking }); dm.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aA;attribute vec4 aB;attribute float aP;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VB); }; dm.customProgramCacheKey = () => 'city-d';
      const G = this.group = new T.Group(); G.matrixWorldAutoUpdate = false; scene.add(G); const g = geo(true); this.cells = []; let s = 0; this.start = new Int32Array(D.cnt.length + 1);
      D.cnt.forEach((c, k) => {
        this.start[k] = s; if (c) { const i = k % D.cx, j = (k / D.cx) | 0, x = i * D.chunk - hw + D.chunk / 2, z = j * D.chunk - hh + D.chunk / 2; let y0 = 1e9, y1 = -1e9; for (let e = s; e < s + c; e++) { y0 = Math.min(y0, a[e * 4 + 1]); y1 = Math.max(y1, a[e * 4 + 1] + a[e * 4 + 3]); }
          const ig = new T.InstancedBufferGeometry(); ig.index = g.I; ig.setAttribute('position', g.P); ig.setAttribute('normal', g.N); ig.setAttribute('aP', g.A); ig.setAttribute('aA', new T.InterleavedBufferAttribute(ia, 4, s * 4)); ig.setAttribute('aB', new T.InterleavedBufferAttribute(ib, 4, s * 4)); ig._maxInstanceCount = c; ig.instanceCount = c; ig.boundingSphere = new T.Sphere(new T.Vector3(x, (y0 + y1) / 2, z), Math.hypot(D.chunk * .72, (y1 - y0) / 2) + 20);
          const m = new T.Mesh(ig, this.mat); m.matrixAutoUpdate = false; m.receiveShadow = true; m.customDepthMaterial = this.depth; G.add(m); this.cells.push({ m, ig, c, x, z }); } s += c; }); this.start[D.cnt.length] = s;
      G.updateMatrixWorld(true);
    }
    update(p) { const q = this.q; if (this.l && Math.hypot(this.l.x - p.x, this.l.z - p.z) < 60) return; this.l = { x: p.x, z: p.z }; for (const k of this.cells) { const d = Math.max(0, Math.hypot(k.x - p.x, k.z - p.z) - 300); k.m.visible = d < q.city; if (!k.m.visible) continue; const f = d < q.city0 ? 1 : d < q.city0 * 2.4 ? .62 : d < q.city * .6 ? .30 : .14; k.ig.instanceCount = Math.max(1, Math.round(k.c * f)); k.m.castShadow = d < 420; } }
    /* çarpışma: noktanın üzerindeki en yüksek çatı (yoksa -inf) */
    roof(x, z, r = 0) {
      const D = B.bld, hw = B.map.W / 2, hh = B.map.H / 2, i0 = Math.floor((x + hw) / D.chunk), j0 = Math.floor((z + hh) / D.chunk); let best = -Infinity; const u = (x + hw) / D.chunk - i0, v = (z + hh) / D.chunk - j0;
      for (let j = v < .12 ? -1 : 0; j <= (v > .88 ? 1 : 0); j++) for (let i = u < .12 ? -1 : 0; i <= (u > .88 ? 1 : 0); i++) { const ci = i0 + i, cj = j0 + j; if (ci < 0 || cj < 0 || ci >= D.cx || cj >= D.cz) continue; const k = cj * D.cx + ci; for (let e = this.start[k], E = this.start[k + 1]; e < E; e++) { const dx = x - this.a[e * 4], dz = z - this.a[e * 4 + 2]; if (dx > 62 || dx < -62 || dz > 62 || dz < -62) continue; const t = this.b8[e * 4 + 2] * .01227185, c = Math.cos(t), s = Math.sin(t); if (Math.abs(dx * c + dz * s) < this.L[e] * .25 + r && Math.abs(-dx * s + dz * c) < this.W[e] * .25 + r) { const h = this.a[e * 4 + 1] + this.a[e * 4 + 3]; if (h > best) best = h; } } }
      return best;
    }
  };
})();
