/* Boğaz suyu: dalga, yansıma, köpük, güneş yakamozu */
(() => {
  const B = BGZ, T = THREE;
  function waveTex() { /* döşenebilir dalga: RG eğim, B yükseklik */
    const n = 256, H = new Float32Array(n * n), R = B.rng(42), W = []; for (let i = 0; i < 64; i++) { const a = R() * 6.283, k = 2 + Math.pow(R(), 1.5) * 30; const kx = Math.round(Math.cos(a) * k), ky = Math.round(Math.sin(a) * k); if (!kx && !ky) continue; W.push([kx, ky, R() * 6.283, 1 / Math.pow(Math.hypot(kx, ky), 1.15) * (.6 + .4 * Math.cos(a - .5))]); }
    const S = new Float32Array(4096); for (let i = 0; i < 4096; i++) S[i] = Math.sin(i / 4096 * 6.2831853);
    for (const [kx, ky, p, a] of W) for (let y = 0, o = 0; y < n; y++) for (let x = 0; x < n; x++, o++) { const s = S[(((kx * x + ky * y) / n + p / 6.2831853) * 4096 | 0) & 4095]; H[o] += a * (s - .35 * (1 - s * s)); }
    const d = new Uint8Array(n * n * 4); let mn = 1e9, mx = -1e9; for (const h of H) { mn = Math.min(mn, h); mx = Math.max(mx, h); } for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const o = y * n + x, r = H[y * n + (x + 1) % n] - H[y * n + (x + n - 1) % n], u = H[((y + 1) % n) * n + x] - H[((y + n - 1) % n) * n + x]; d[o * 4] = B.clamp(128 + r * 190, 0, 255); d[o * 4 + 1] = B.clamp(128 + u * 190, 0, 255); d[o * 4 + 2] = (H[o] - mn) / (mx - mn) * 255; d[o * 4 + 3] = 255; }
    const t = new T.DataTexture(d, n, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
  }
  B.Water = class {
    constructor(scene, ter, q) {
      const R = 96, S = 120, P = [0, 0, 0], I = []; for (let i = 0; i < R; i++) { const r = 2.2 * Math.pow(34000 / 2.2, i / (R - 1)); for (let j = 0; j < S; j++) { const a = j / S * 6.2831853; P.push(Math.cos(a) * r, 0, Math.sin(a) * r); } } for (let j = 0; j < S; j++) I.push(0, 1 + (j + 1) % S, 1 + j); for (let i = 0; i < R - 1; i++) for (let j = 0; j < S; j++) { const a = 1 + i * S + j, b = 1 + i * S + (j + 1) % S; I.push(a, b, a + S, b, b + S, a + S); }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I);
      this.rt = new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, samples: 0 }); this.vp = new T.Matrix4(); this.cam = new T.PerspectiveCamera(); this.wave = waveTex();
      this.u = { ...B.U, uWave: { value: this.wave }, uSd: { value: ter.sdTex }, uMap: ter.uni.uMap, uRef: { value: this.rt.texture }, uRefM: { value: this.vp }, uRefOn: { value: 0 }, uC: { value: new T.Vector2() }, uSea: { value: .55 }, uDr: { value: new T.Vector4(0, 0, 0, 0) }, uFireL: { value: new T.Vector4(0, 0, 0, 0) } };
      const GER = `vec3 ger(vec2 p,float t,float f){vec3 o=vec3(0.);vec2 d[4];d[0]=vec2(.8,.6);d[1]=vec2(-.35,.94);d[2]=vec2(.97,-.24);d[3]=vec2(.12,-.99);float L[4];L[0]=23.;L[1]=13.;L[2]=7.7;L[3]=4.3;float A[4];A[0]=.30;A[1]=.17;A[2]=.10;A[3]=.055;for(int i=0;i<4;i++){float k=6.2831853/L[i];float w=sqrt(9.8*k);float ph=dot(d[i],p)*k-w*t;o.xz+=d[i]*A[i]*cos(ph)*.8;o.y+=A[i]*sin(ph);}return o*f;}`;
      this.mat = new T.ShaderMaterial({ uniforms: this.u, vertexShader: `uniform vec2 uC;uniform float uTime,uSea;varying vec3 vWP;varying float vA;${GER}void main(){vec2 p=position.xz+uC;float r=length(position.xz);float f=uSea*smoothstep(420.,60.,r);vec3 o=ger(p,uTime,f);vA=o.y;vWP=vec3(p.x+o.x,o.y,p.y+o.z);gl_Position=projectionMatrix*viewMatrix*vec4(vWP,1.);}`,
        fragmentShader: `varying vec3 vWP;varying float vA;uniform float uTime,uSea,uRefOn;uniform vec3 uAmb;uniform sampler2D uWave,uSd,uRef;uniform vec4 uMap,uDr,uFireL;uniform mat4 uRefM;${B.GLSL_SKY}${B.GLSL_NOISE}
        vec2 sl(vec2 p){return texture2D(uWave,p).rg*2.-1.;}
        void main(){vec3 V=vWP-cameraPosition;float L=length(V);V/=L;vec2 p=vWP.xz;float t=uTime;float px=L*.0012/max(.03,-V.y);
          vec2 st=vec2(.25,1.);float n0=fbm2(p*.0016+vec2(0.,t*.004));float calm=smoothstep(.35,.62,fbm2(p*vec2(.0042,.0021)+4.+vec2(0.,t*.006)));
          vec2 s=sl(p/9.+vec2(.030,.021)*t)*.55*smoothstep(5.,.6,px)+sl(p/31.*mat2(.8,.6,-.6,.8)-vec2(.021,-.013)*t)*.62*smoothstep(16.,2.5,px)+sl(p/97.*mat2(.3,.95,-.95,.3)+vec2(.008,.011)*t)*.55*smoothstep(60.,8.,px)+sl(p/2.9*mat2(-.7,.7,-.7,-.7)+vec2(.06,-.04)*t)*.35*smoothstep(1.4,.2,px)+sl(p/410.+vec2(.002,-.003)*t)*.22;
          float str=(.13+.17*uSea)*mix(1.,.55,calm);vec3 N=normalize(vec3(-s.x*str,1.,-s.y*str));if(dot(N,-V)<.02)N=normalize(N+V*(.02-dot(N,-V))*-1.);
          float sd=(texture2D(uSd,(p-uMap.xy)*uMap.zw*vec2(1120./1121.,1344./1345.)+vec2(.5/1121.,.5/1345.)).r*255.-128.)*3.;
          float nv=max(dot(N,-V),0.);float F=.02+.98*pow(1.-nv,5.);F=mix(F,F*.72,smoothstep(300.,6000.,L));
          vec3 R=reflect(V,N);R.y=max(abs(R.y),.02);vec3 rf=skyL(normalize(R));
          if(uRefOn>.01){vec4 c=uRefM*vec4(vWP.x,0.,vWP.z,1.);vec2 uv=c.xy/c.w*.5+.5;uv+=N.xz*vec2(.55,.9)*clamp(26./(L+20.),.045,.5);uv=clamp(uv,.002,.998);vec4 q=texture2D(uRef,uv);rf=mix(rf,q.rgb,q.a*uRefOn);}
          /* su rengi: derinden gelen saçılma + sığlık */
          vec3 E=uSunCol*max(uSunDir.y,0.)*.32+uAmb*.9;float sh=smoothstep(-70.,-2.,sd);vec3 deep=mix(vec3(.0052,.0260,.0330),vec3(.0078,.0350,.0385),n0);vec3 body=mix(deep,vec3(.022,.085,.074),sh*sh*.8)*E;
          body+=vec3(.010,.062,.056)*uSunCol*pow(max(dot(V,normalize(vec3(uSunDir.x,0.,uSunDir.z))),0.),2.)*max(0.,vA+.12)*.30*smoothstep(400.,40.,L);
          vec3 c=mix(body,rf,F);
          /* güneş/ay yakamozu */
          vec3 H=normalize(uSunDir-V);float nh=max(dot(N,H),0.);float ro=mix(.045,.16,smoothstep(20.,2500.,L));float a2=ro*ro*ro*ro;a2=max(a2,ro*ro*.02);float dn=nh*nh*(a2-1.)+1.;float D=a2/(3.1416*dn*dn);float Fs=.02+.98*pow(1.-max(dot(H,-V),0.),5.);c+=uSunCol*min(D*Fs*.25/max(nv,.12),mix(9.,3.,uNight))*smoothstep(-.01,.03,uSunDir.y);
          /* köpük: kıyı, tepecik, ejderhanın rüzgârı */
          float fn=fbm2(p*.55+vec2(t*.10,-t*.07)),f2=vn(p*2.3+t*.35);float sw=sd+4.*sin(t*.7+fbm2(p*.05)*9.);float shore=smoothstep(-11.,-3.,sw)*smoothstep(9.,1.,sw);float fo=shore*smoothstep(.48,.78,fn+.22*f2)*.6;fo+=smoothstep(.30,.52,vA)*smoothstep(.45,.75,fn)*.35*uSea;
          vec2 dv=p-uDr.xy;float dr=length(dv);float ring=uDr.w*smoothstep(26.,4.,dr)*(.55+.45*sin(dr*1.6-t*13.));fo+=ring*smoothstep(.35,.8,fn+.4*f2)*1.1;fo*=smoothstep(3.5,.4,px*.35);
          c=mix(c,(uSunCol*max(uSunDir.y,.02)*.27+uAmb*.30)*.95,sat(fo));
          float fd=length(vec3(vWP-uFireL.xyz));c+=vec3(1.,.38,.08)*uFireL.w*(pow(max(dot(reflect(V,N),normalize(uFireL.xyz-vWP)),0.),18.)*2.+.05)/(1.+fd*fd*.004);
          gl_FragColor=vec4(bgzFog(c,vWP),1.);}` });
      this.mesh = new T.Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; scene.add(this.mesh); this.scene = scene; this.q = q;
    }
    size(w, h) { const k = this.q.refl; if (k) this.rt.setSize(Math.max(64, w * k | 0), Math.max(64, h * k | 0)); }
    /* düzlemsel yansıma: kamera deniz yüzeyine göre aynalanır */
    reflect(r, cam, hide) {
      const on = this.q.refl ? B.ss(620, 260, cam.position.y) : 0; this.u.uRefOn.value = on; this.u.uC.value.set(Math.round(cam.position.x / 4) * 4, Math.round(cam.position.z / 4) * 4); if (on < .01) return;
      const c = this.cam; c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrixInverse.copy(cam.projectionMatrixInverse); const S = new T.Matrix4().makeScale(1, -1, 1); c.matrixAutoUpdate = false; c.matrixWorldAutoUpdate = false; c.matrixWorld.copy(S).multiply(cam.matrixWorld); c.matrixWorldInverse.copy(c.matrixWorld).invert(); c.position.setFromMatrixPosition(c.matrixWorld);
      this.vp.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); const vis = hide.map(o => o.visible); hide.forEach(o => o.visible = false); this.mesh.visible = false; const sa = r.shadowMap.autoUpdate; r.shadowMap.autoUpdate = false; B.U.uReflPass.value = 1;
      const gl = r.getContext(); r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.clear(); gl.frontFace(gl.CW); const st = r.state.setMaterial; r.state.setMaterial = (m, cw) => st.call(r.state, m, !cw); r.render(this.scene, c); r.state.setMaterial = st; r.setRenderTarget(null);
      B.U.uReflPass.value = 0; r.shadowMap.autoUpdate = sa; this.mesh.visible = true; hide.forEach((o, i) => o.visible = vis[i]);
    }
  };
})();
