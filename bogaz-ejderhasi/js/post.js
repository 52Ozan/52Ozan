/* Görüntü zinciri: HDR sahne -> hacimsel bulutlar -> parlama -> ton eşleme */
(() => {
  const B = BGZ, T = THREE, F = B.FSQ;
  function noise3() { /* 64³ döşenebilir Perlin-Worley */
    const n = 64, d = new Uint8Array(n * n * n * 2), R = B.rng(11), grid = (c) => { const g = new Float32Array(c * c * c * 3); for (let i = 0; i < g.length; i++) g[i] = R(); return g; }, C = [4, 8, 16].map(c => [c, grid(c)]), V = [4, 8, 16].map(c => { const g = new Float32Array(c * c * c); for (let i = 0; i < g.length; i++) g[i] = R(); return [c, g]; });
    const wor = ([c, g], x, y, z) => { x *= c; y *= c; z *= c; const X = x | 0, Y = y | 0, Z = z | 0; let m = 9; for (let k = -1; k < 2; k++) for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const o = (((Z + k + c) % c) * c + (Y + j + c) % c) * c + (X + i + c) % c, a = X + i + g[o * 3] - x, b = Y + j + g[o * 3 + 1] - y, e = Z + k + g[o * 3 + 2] - z, q = a * a + b * b + e * e; if (q < m) m = q; } return 1 - Math.sqrt(m); };
    const val = ([c, g], x, y, z) => { x *= c; y *= c; z *= c; const X = x | 0, Y = y | 0, Z = z | 0; let u = x - X, v = y - Y, w = z - Z; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); const G = (i, j, k) => g[(((Z + k) % c) * c + (Y + j) % c) * c + (X + i) % c], L = B.lerp; return L(L(L(G(0, 0, 0), G(1, 0, 0), u), L(G(0, 1, 0), G(1, 1, 0), u), v), L(L(G(0, 0, 1), G(1, 0, 1), u), L(G(0, 1, 1), G(1, 1, 1), u), v), w); };
    for (let k = 0, o = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++, o += 2) { const x = i / n, y = j / n, z = k / n, w = wor(C[0], x, y, z) * .6 + wor(C[1], x, y, z) * .28 + wor(C[2], x, y, z) * .12, p = val(V[0], x, y, z) * .5 + val(V[1], x, y, z) * .32 + val(V[2], x, y, z) * .18; d[o] = B.clamp((w * .72 + p * .42) * 255 - 12, 0, 255); d[o + 1] = B.clamp((wor(C[1], x, y, z) * .6 + wor(C[2], x, y, z) * .4) * 255, 0, 255); }
    const t = new T.Data3DTexture(d, n, n, n); t.format = T.RGFormat; t.type = T.UnsignedByteType; t.minFilter = t.magFilter = T.LinearFilter; t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t;
  }
  const mat = (fs, u, o) => new T.ShaderMaterial({ vertexShader: F.vs, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
  B.Post = class {
    constructor(r, q) {
      this.r = r; this.q = q; const H = { type: T.HalfFloatType, depthBuffer: false, minFilter: T.LinearFilter, magFilter: T.LinearFilter };
      this.main = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, samples: q.msaa, depthBuffer: true, minFilter: T.LinearFilter, magFilter: T.LinearFilter }); this.main.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType);
      this.cl = [0, 1].map(() => new T.WebGLRenderTarget(4, 4, H)); this.bl = Array.from({ length: 6 }, () => new T.WebGLRenderTarget(4, 4, H)); this.bu = Array.from({ length: 5 }, () => new T.WebGLRenderTarget(4, 4, H)); this.fr = 0; this.pvp = new T.Matrix4(); this.first = true;
      const n3 = q.cloud ? noise3() : null; this.cover = .47;
      this.cu = { ...B.U, tD: { value: this.main.depthTexture }, tN: { value: n3 }, tH: { value: null }, iVP: { value: new T.Matrix4() }, pVP: { value: this.pvp }, cp: { value: new T.Vector3() }, uCov: { value: .47 }, uFr: { value: 0 }, uHist: { value: 0 }, uSteps: { value: 1 } };
      this.cloudMat = mat(`precision highp sampler3D;varying vec2 vUv;uniform sampler2D tD,tH;uniform sampler3D tN;uniform mat4 iVP,pVP;uniform vec3 cp,uAmb;uniform float uCov,uFr,uHist,uTime;${B.GLSL_SKY}
        const float B0=780.,B1=1650.;
        float den(vec3 p,bool hi){float h=(p.y-B0)/(B1-B0);if(h<0.||h>1.)return 0.;vec3 w=p+vec3(uTime*9.,0.,uTime*3.);float big=textureLod(tN,vec3(w.xz/15500.,.31).xzy,0.).r;float cv=uCov+(big-.52)*.95;float b=textureLod(tN,w/vec3(3100.,2500.,3100.),0.).r;
          float pr=smoothstep(0.,.10,h)*smoothstep(1.,.35,h);float d=b*pr-(1.-cv);if(d<=0.)return 0.;if(hi){float e=textureLod(tN,w/vec3(640.,560.,640.)+.3,0.).g;d-=(1.-e)*.20*(1.-smoothstep(.0,.35,d));}return max(d,0.)*.055;}
        float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
        void main(){float z=texture2D(tD,vUv).r;vec4 q=iVP*vec4(vUv*2.-1.,z*2.-1.,1.);vec3 wp=q.xyz/q.w;vec4 qf=iVP*vec4(vUv*2.-1.,1.,1.);vec3 rd=normalize(qf.xyz/qf.w-cp);float mx=length(wp-cp);if(z>=1.||cp.y<B0||mx<220.)mx=1e6;
          float t0=0.,t1=mx;if(abs(rd.y)<1e-4)rd.y=1e-4;float a=(B0-cp.y)/rd.y,b=(B1-cp.y)/rd.y;t0=max(min(a,b),0.);t1=min(max(a,b),mx);t1=min(t1,t0+7500.);vec4 o=vec4(0.,0.,0.,1.);float far=t0;
          if(t1>t0&&t0<26000.){float N=30.;float ds=(t1-t0)/N;ds=min(ds,260.);float j=fract(hash(gl_FragCoord.xy)+uFr*.61803);float t=t0+ds*j;float mu=dot(rd,uSunDir);
            float ph=mix(.0796*(1.-.64)/pow(1.+.64-1.6*mu,1.5)*1.0,.0796*(1.-.09)/pow(1.+.09+.6*mu,1.5),.35)+.035;vec3 am=uAmb*.36;vec3 sc=vec3(0.);float T=1.;float wd=0.,ws=0.;
            for(int i=0;i<44;i++){if(t>t1||T<.02)break;vec3 p=cp+rd*t;float d=den(p,true);if(d>0.){float ls=0.;float s=45.;vec3 lp=p;for(int k=0;k<5;k++){lp+=uSunDir*s;ls+=den(lp,k<2)*s;s*=1.65;}
                float bt=exp(-ls)*.75+exp(-ls*.22)*.25;float h=(p.y-B0)/(B1-B0);vec3 L=uSunCol*bt*ph*3.4*(1.-.6*exp(-d*220.))+am*mix(.45,1.15,h);float dt=exp(-d*ds);vec3 S=L*(1.-dt);sc+=T*S;ws+=T*(1.-dt);wd+=T*(1.-dt)*t;T*=dt;}
              t+=ds*(1.+.018*float(i));}
            if(ws>0.){float dd=wd/ws;vec3 e=exp(-dd*uFog.x*.85*vec3(.82,1.,1.22));vec3 s=skyL(normalize(vec3(rd.x,abs(rd.y)*.35+.035,rd.z)));sc=sc*e+s*(1.-e)*(1.-T);far=dd;}
            float fd=smoothstep(26000.,15000.,t0);sc*=fd;T=mix(1.,T,fd);o=vec4(sc,T);}
          vec4 pc=pVP*vec4(cp+rd*max(far,1200.),1.);vec2 pu=pc.xy/pc.w*.5+.5;float ok=uHist*step(0.,pu.x)*step(pu.x,1.)*step(0.,pu.y)*step(pu.y,1.)*step(0.,pc.w)*(z>=1.?1.:.55);gl_FragColor=mix(o,texture2D(tH,pu),ok);}`, this.cu);
      this.dn = mat(`varying vec2 vUv;uniform sampler2D t;uniform vec2 px;uniform float k;uniform float ex;void main(){vec3 c=texture2D(t,vUv).rgb*.25;c+=(texture2D(t,vUv+px*vec2(-1.,-1.)).rgb+texture2D(t,vUv+px*vec2(1.,-1.)).rgb+texture2D(t,vUv+px*vec2(-1.,1.)).rgb+texture2D(t,vUv+px*vec2(1.,1.)).rgb)*.1875;if(k>.5){c=min(c*ex,vec3(30.));float l=max(c.r,max(c.g,c.b));c*=smoothstep(.75,2.2,l);}gl_FragColor=vec4(c,1.);}`, { t: { value: null }, px: { value: new T.Vector2() }, k: { value: 0 }, ex: { value: 1 } });
      this.up = mat(`varying vec2 vUv;uniform sampler2D a,b;uniform vec2 px;void main(){vec3 c=texture2D(a,vUv).rgb;vec3 s=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)s+=texture2D(b,vUv+px*vec2(x,y)).rgb*(x==0&&y==0?4.:x==0||y==0?2.:1.);gl_FragColor=vec4(c+s/16.*.85,1.);}`, { a: { value: null }, b: { value: null }, px: { value: new T.Vector2() } });
      this.fin = mat(`varying vec2 vUv;uniform sampler2D tC,tB,tL,tD;uniform float ex,uTime,uCl,uSpeed,uFlash,asp,uAA,uCy;uniform vec2 px;uniform vec4 sun;uniform vec3 uSunCol;
        vec3 aces(vec3 c){c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081);return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*c,0.,1.);}
        float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
        vec3 scene(vec2 u){vec3 c=texture2D(tC,u).rgb;if(uCl>.5){float z=texture2D(tD,u).r;float dz=42000./(42000.-z*41999.);if(z>=1.||(uCy>780.&&dz>220.)){vec4 l=texture2D(tL,u);c=c*l.a+l.rgb;}}return c;}
        void main(){vec2 d=vUv-.5;float r2=dot(d,d);vec2 u=vUv;vec3 c;
          if(uSpeed>.01){c=vec3(0.);float w=0.;float m=smoothstep(.10,.5,r2)*uSpeed*.035;float j=h(gl_FragCoord.xy);for(int i=0;i<6;i++){float k=(float(i)+j)/6.;c+=scene(u-d*k*m);w+=1.;}c/=w;}else c=scene(u);
          if(uAA>.5){vec3 e=(scene(u+vec2(px.x,0.))+scene(u-vec2(px.x,0.))+scene(u+vec2(0.,px.y))+scene(u-vec2(0.,px.y)))*.25;c=max(vec3(0.),c+clamp((c-e)*.35,-.25*c,.35*c));}
          c*=ex;c+=texture2D(tB,vUv).rgb*.085;
          if(sun.z>.0){float vis=0.;for(int i=0;i<5;i++)vis+=step(1.,texture2D(tD,sun.xy+vec2(cos(float(i)*2.4),sin(float(i)*2.4)*asp)*.004*float(i)).r);vis*=.2*sun.z;vec2 s=(vUv-sun.xy)*vec2(asp,1.);vec3 sc=uSunCol/max(max(uSunCol.r,uSunCol.g),max(uSunCol.b,1e-3));c+=sc*vis*(.10/(1.+length(s)*9.)+.006/(.02+abs(s.y)*9.+length(s)*1.5));vec2 g=(vUv-(1.-sun.xy))*vec2(asp,1.);c+=vis*vec3(.05,.10,.07)*smoothstep(.16,.13,length(g))*.10;vec2 g2=(vUv-.5-(.5-sun.xy)*.45)*vec2(asp,1.);c+=vis*vec3(.12,.06,.03)*smoothstep(.07,.05,length(g2))*.12;}
          c*=1.-r2*.62;c=aces(c*1.12);c=pow(c,vec3(1./2.2));c=mix(c,c*c*(3.-2.*c),.16);float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.07);c+=uFlash;c+=(h(gl_FragCoord.xy+fract(uTime)*91.)-.5)*.016;gl_FragColor=vec4(c,1.);}`,
        { tC: { value: this.main.texture }, tB: { value: this.bu[0].texture }, tL: { value: null }, tD: { value: this.main.depthTexture }, ex: { value: 1 }, uTime: B.U.uTime, uCl: { value: 0 }, uSpeed: { value: 0 }, uFlash: { value: 0 }, uCy: { value: 0 }, asp: { value: 1 }, uAA: { value: 0 }, px: { value: new T.Vector2() }, sun: { value: new T.Vector4() }, uSunCol: B.U.uSunCol });
    }
    size(w, h) { this.w = w; this.h = h; this.main.setSize(w, h); const c = this.q.cloud || 1; this.cl.forEach(t => t.setSize(Math.max(8, w * c | 0), Math.max(8, h * c | 0))); let a = w, b = h; this.bl.forEach((t, i) => { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); t.setSize(a, b); if (i < 5) this.bu[i].setSize(a, b); }); this.first = true; this.fin.uniforms.asp.value = w / h; this.fin.uniforms.px.value.set(1 / w, 1 / h); }
    render(scene, cam, o) {
      if (o.cut) this.first = true;
      const r = this.r; r.setRenderTarget(this.main); r.setClearColor(0, 1); r.clear(); r.render(scene, cam); const vp = new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
      if (this.q.cloud) { const u = this.cu, k = this.fr & 1; this.fr++; u.iVP.value.copy(vp).invert(); u.cp.value.copy(cam.position); u.uFr.value = this.fr % 64; u.uCov.value = this.cover; u.tH.value = this.cl[1 - k].texture; u.uHist.value = this.first ? 0 : .86; F.draw(r, this.cloudMat, this.cl[k]); this.first = false; this.fin.uniforms.tL.value = this.cl[k].texture; this.fin.uniforms.uCl.value = 1; this.pvp.copy(vp); }
      const d = this.dn.uniforms; let src = this.main.texture, w = this.w, h = this.h; this.bl.forEach((t, i) => { d.t.value = src; d.px.value.set(1 / w, 1 / h); d.k.value = i ? 0 : 1; d.ex.value = o.ex; F.draw(r, this.dn, t); src = t.texture; w = t.width; h = t.height; });
      const u = this.up.uniforms; for (let i = 4; i >= 0; i--) { const b = i === 4 ? this.bl[5] : this.bu[i + 1]; u.a.value = this.bl[i].texture; u.b.value = b.texture; u.px.value.set(1 / b.width, 1 / b.height); F.draw(r, this.up, this.bu[i]); }
      const f = this.fin.uniforms; f.ex.value = o.ex; f.uSpeed.value = o.speed || 0; f.uFlash.value = o.flash || 0; f.uAA.value = 1; f.uCy.value = cam.position.y; const s = B.U.uSunDir.value.clone().multiplyScalar(3e4).add(cam.position).project(cam); const vis = s.z < 1 && Math.abs(s.x) < 1.1 && Math.abs(s.y) < 1.1; const F0 = new T.Vector3(); cam.getWorldDirection(F0); f.sun.value.set(s.x * .5 + .5, s.y * .5 + .5, vis && F0.dot(B.U.uSunDir.value) > 0 ? (1 - B.U.uNight.value) * B.ss(-.03, .02, B.U.uSunDir.value.y) : 0, 0);
      F.draw(r, this.fin, null);
    }
  };
})();
