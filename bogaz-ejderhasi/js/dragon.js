/* Ejderha: iskeletli gövde, yarı saydam kanat zarları, pullu deri, prosedürel uçuş animasyonu ve binici */
(() => {
  const B = BGZ, T = THREE, { lerp, sat, ss, damp } = B;
  B.SKINS = {
    kizil: { ad: 'Kızıl', a: [.24, .044, .028], b: [.070, .022, .018], belly: [.40, .20, .10], mem: [.36, .060, .026], glow: [1.0, .30, .09], eye: [1.0, .55, .08], horn: [.055, .045, .038] },
    obsidyen: { ad: 'Obsidyen', a: [.062, .068, .082], b: [.024, .025, .031], belly: [.17, .155, .14], mem: [.13, .085, .072], glow: [.95, .30, .12], eye: [.95, .22, .05], horn: [.10, .088, .072] },
    firuze: { ad: 'Firuze', a: [.022, .155, .150], b: [.014, .048, .060], belly: [.36, .34, .22], mem: [.045, .20, .185], glow: [.10, .85, .62], eye: [1.0, .80, .15], horn: [.16, .135, .10] }
  };
  /* Pul dokusu: RG=eğim değil doğrudan yükseklik R, ton G */
  function scaleTex() {
    const n = 512, d = new Uint8Array(n * n * 4), R = B.rng(7), nx = 12, ny = 16, rnd = Array.from({ length: nx * ny }, () => R());
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = x / n * nx, v = y / n * ny; let best = -1, id = 0, e = 0;
      for (let r = Math.floor(v) + 1; r >= Math.floor(v) - 1; r--) { const off = (r & 1) * .5, c = Math.floor(u - off + .5); for (let k = -1; k <= 1; k++) { const cx = c + k + off, dx = u - cx, dy = v - r; const w = .56 - .16 * Math.max(0, dy), q = Math.pow(Math.abs(dx) / w, 2.3) + Math.pow(Math.abs(dy - .12) / .98, 2.3); if (q < 1) { const h = (1 - Math.pow(q, 1.6)) * .55 + .45 * sat(.5 + dy * .55) + .03 * r / ny; if (h > best) { best = h; id = ((r + ny) % ny) * nx + ((c + k + nx) % nx); e = 1 - q; } } } }
      const i = (y * n + x) * 4; d[i] = 255 * sat(best); d[i + 1] = 255 * rnd[id]; d[i + 2] = 255 * sat(e * 1.6); d[i + 3] = 255;
    }
    const t = new T.DataTexture(d, n, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
  }
  B.Dragon = class {
    constructor(scene, skin) {
      const D = B.dragonData, raw = B.bytes(D.b64), nv = D.nv, u16 = new Uint16Array(raw.buffer, 0, nv * 3), pos = new Float32Array(nv * 3);
      for (let i = 0; i < nv * 3; i++) pos[i] = D.lo[i % 3] + u16[i] / 65535 * (D.hi[i % 3] - D.lo[i % 3]);
      let o = nv * 6; const nrm = new Int8Array(raw.buffer, o, nv * 3); o += nv * 3; const col = new Uint8Array(raw.buffer, o, nv * 4); o += nv * 4; const si = new Uint8Array(raw.buffer, o, nv * 4); o += nv * 4; const sw = new Uint8Array(raw.buffer, o, nv * 4);
      const idx = new Uint16Array(raw.buffer, D.io, D.nf * 3), P = new T.BufferAttribute(pos, 3), mk = (a, b) => { const g = new T.BufferGeometry(); g.setAttribute('position', P); g.setAttribute('normal', new T.BufferAttribute(nrm, 3, true)); g.setAttribute('aMat', new T.BufferAttribute(col, 4, true)); g.setAttribute('skinIndex', new T.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new T.BufferAttribute(sw, 4, true)); g.setIndex(new T.BufferAttribute(idx.subarray(a * 3, b * 3), 1)); g.boundingSphere = new T.Sphere(new T.Vector3(0, 0, 1), 20); return g; };
      this.b = {}; this.bones = D.bones.map(q => { const b = new T.Bone(); b.name = q[0]; const p = q[1] >= 0 ? D.bones[q[1]] : null; b.position.set(q[2] - (p ? p[2] : 0), q[3] - (p ? p[3] : 0), q[4] - (p ? p[4] : 0)); this.b[q[0]] = b; b.userData.r = b.position.clone(); return b; }); D.bones.forEach((q, i) => { if (q[1] >= 0) this.bones[q[1]].add(this.bones[i]); });
      this.root = new T.Group(); this.model = new T.Group(); this.root.add(this.model); scene.add(this.root); this.model.add(this.bones[0]); this.bones[0].updateMatrixWorld(true);
      const sk = new T.Skeleton(this.bones);
      const V3 = a => ({ value: new T.Vector3(...a) }), st = scaleTex(); this.u = { cA: V3([0, 0, 0]), cB: V3([0, 0, 0]), cBelly: V3([0, 0, 0]), cMem: V3([0, 0, 0]), cGlow: V3([0, 0, 0]), cHorn: V3([0, 0, 0]), uScale: { value: st }, uBillow: { value: .5 }, uFlut: { value: .1 }, uFire: { value: 0 }, uWet: { value: 0 } };
      const vP = 'attribute vec4 aMat;varying vec4 vM;varying vec3 vR,vRN;', vB = 'vM=aMat;vR=position;vRN=normal;';
      this.skinMat = B.patch(new T.MeshStandardMaterial({ roughness: .5, metalness: 0, envMapIntensity: 1 }), {
        key: 'dragon-skin', uniforms: this.u, vPars: vP, vBegin: vB,
        fPars: `varying vec4 vM;varying vec3 vR,vRN;uniform sampler2D uScale;uniform vec3 cA,cB,cBelly,cGlow,cHorn;uniform float uFire,uWet;
          float sclS(){return mix(.62,1.25,smoothstep(-5.8,-7.4,vR.z))*mix(1.,1.35,smoothstep(3.5,11.,vR.z));}
          vec4 scl(vec3 p,vec3 w){float k=sclS();return texture2D(uScale,vec2(-p.z,p.y)*k)*w.x+texture2D(uScale,vec2(p.x,p.z)*k)*w.y+texture2D(uScale,p.xy*k)*w.z;}
          float bodyH(vec3 p,vec3 w){float h=scl(p,w).r*.85;float pl=fract(p.z*2.6+.35*abs(p.x));float bl=smoothstep(.0,.16,pl)*(1.-.45*pl);h=mix(h,bl*1.1,smoothstep(.45,.75,vM.g)*(1.-vM.a));h*=1.-vM.a;h*=1.-.8*vM.b;h+=.10*vn(p.zy*9.+p.x*7.);return h;}
          vec3 gW(){vec3 w=pow(abs(normalize(vRN)),vec3(5.));return w/(w.x+w.y+w.z);}`,
        fColor: `vec3 gw=gW();vec4 sc=scl(vR,gw);float top=smoothstep(-.25,.85,normalize(vRN).y);float nz=fbm2(vR.zy*.9+vR.x*.6);
          vec3 kc=mix(cA,cB,sat(top*.75+nz*.7-.25));kc*=.62+.75*sc.g;kc=mix(kc,cBelly*(.75+.5*nz),smoothstep(.25,.8,vM.g)*(1.-vM.a));
          float str=smoothstep(.52,.70,fbm2(vec2(vR.z*1.3,atan(vR.x,vR.y)*1.2)+3.));kc=mix(kc,cB*.6,str*.6*(1.-vM.g));
          kc*=mix(.45,1.15,sc.b);kc=mix(kc,vec3(.12,.012,.012),vM.b);
          vec3 hc=mix(cHorn*.55,cHorn*2.6,vM.g)*(.72+.45*vn(vec2(vM.g*60.,1.)));kc=mix(kc,hc,step(.5,vM.a));
          float strap=(1.-smoothstep(.07,.085,abs(vR.z+1.38)))*step(abs(vR.x),1.35)*(1.-vM.a);strap=max(strap,(1.-smoothstep(.07,.085,abs(vR.z+2.62)))*step(abs(vR.x),1.3)*(1.-vM.a));kc=mix(kc,vec3(.055,.026,.012)*(.8+.5*vn(vR.xy*30.)),strap);
          float aoV=mix(1.,vM.r,.6);diffuseColor.rgb=kc*aoV;`,
        fRough: `roughnessFactor=mix(mix(.62,.36,sc.r),.30,step(.5,vM.a));roughnessFactor=mix(roughnessFactor,.12,vM.b);roughnessFactor=mix(roughnessFactor,.16,uWet*.8);roughnessFactor=mix(roughnessFactor,.8,strap);`,
        fNormal: `{vec3 dx=dFdx(vR),dy=dFdy(vR);float h0=bodyH(vR,gw);float amp=mix(.030,.016,smoothstep(-5.8,-7.4,vR.z));float fade=1.-smoothstep(.05,.30,length(dx)+length(dy));vec2 dH=vec2(bodyH(vR+dx,gw)-h0,bodyH(vR+dy,gw)-h0)*amp*fade*(1.-strap);
          vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float det=dot(sx,r1)*faceDirection;vec3 gr=sign(det)*(dH.x*r1+dH.y*r2);normal=normalize(abs(det)*normal-gr);}`,
        fEmissive: `float th=smoothstep(-7.4,-6.2,vR.z)*smoothstep(-3.0,-4.6,vR.z)*smoothstep(.2,.7,vM.g);totalEmissiveRadiance+=vec3(3.2,.62,.07)*uFire*(vM.b*4.5+th*(1.-sc.r)*1.6);`,
        fOut: `{float rim=pow(1.-saturate(dot(normal,normalize(vViewPosition))),4.);outgoingLight+=rim*uAmb*.10*vM.r;}`
      });
      this.memMat = B.patch(new T.MeshStandardMaterial({ roughness: .55, side: T.DoubleSide, envMapIntensity: .5 }), {
        key: 'dragon-mem', uniforms: this.u, vPars: vP + 'uniform float uTime,uBillow,uFlut;',
        vBegin: vB + 'transformed.y+=aMat.g*(uBillow+uFlut*sin(uTime*17.+position.x*1.7+position.z*2.3)*.6+uFlut*sin(uTime*29.-position.z*4.1+position.x)*.4);',
        fPars: `varying vec4 vM;varying vec3 vR,vRN;uniform vec3 cMem,cGlow,cB;uniform float uWet;
          float veins(vec3 p,vec2 q){float n=vn(p.xz*1.3),m=vn(p.xz*3.1+7.);float a=abs(fract(q.y*4.+.30*n)-.5)*(1.+q.x*2.2);float b=abs(fract(q.y*9.+.8*n+.3*m)-.5)*(2.2-q.x)+.12*(1.-smoothstep(.25,.6,q.x));float c=abs(fract(q.x*5.+q.y*6.+1.6*n+.5*m)-.5)*1.6+.10;
            return max(1.-smoothstep(.0,.07,a),.75*max(1.-smoothstep(.0,.09,b),1.-smoothstep(.0,.13,c)));}`,
        fColor: `float vv=veins(vR,vM.rb);float ed=min(vM.b,1.-vM.b);float thick=exp(-ed*9.)*.7+vv*.5+.45*fbm2(vR.xz*1.4);float edge=smoothstep(.93,1.,vM.r+.05*vn(vR.xz*9.));if(vM.r>.985&&vn(vR.xz*3.1)>.62)discard;
          diffuseColor.rgb=mix(cMem,cB*1.6,sat(thick*.85+edge*.5))*(.75+.5*fbm2(vR.xz*4.));`,
        fRough: 'roughnessFactor=mix(.62,.42,vv);roughnessFactor=mix(roughnessFactor,.18,uWet*.7);',
        fNormal: `{vec3 dx=dFdx(vR),dy=dFdy(vR);
          #define MH(p,q) (veins(p,q)*.016+.055*fbm2(p.xz*1.9)+.020*vn(vec2(q.y*26.,q.x*3.)))
          vec2 qq=vM.rb;float h0=MH(vR,qq);vec2 dH=vec2(MH((vR+dx),(qq+dFdx(qq)))-h0,MH((vR+dy),(qq+dFdy(qq)))-h0);vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 fn=normalize(cross(sx,sy));fn*=sign(dot(fn,normal));normal=normalize(mix(normal,fn,.55));
          vec3 r1=cross(sy,normal),r2=cross(normal,sx);float det=dot(sx,r1)*faceDirection;vec3 gr=sign(det)*(dH.x*r1+dH.y*r2);normal=normalize(abs(det)*normal-gr);}`,
        fOut: `{vec3 sl=(viewMatrix*vec4(uSunDir,0.)).xyz;float bk=max(0.,-dot(normal,sl));float fw=pow(max(0.,dot(normalize(vViewPosition),-sl)),3.);float tr=exp(-thick*2.9)*(.55+.7*fbm2(vR.xz*1.1+3.));
          outgoingLight+=uSunCol*cGlow*cMem*tr*(bk*.42+fw*.5*bk)*.5+uAmb*cGlow*cMem*tr*.16;}`
      });
      const mk2 = (g, m) => { const s = new T.SkinnedMesh(g, m); s.bind(sk, new T.Matrix4()); s.castShadow = s.receiveShadow = true; s.frustumCulled = false; this.model.add(s); return s; };
      this.body = mk2(mk(0, D.fsolid), this.skinMat); this.mem = mk2(mk(D.fsolid, D.nf), this.memMat);
      this.mem.customDepthMaterial = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }); this.memMat.shadowSide = T.DoubleSide;
      /* göz */
      this.eyeMat = new T.ShaderMaterial({ uniforms: { ...B.U, c: V3([1, .5, .1]), uL: { value: 1 }, uLid: { value: 0 } }, vertexShader: 'varying vec3 p,n,w;void main(){p=position;n=normalize(normalMatrix*normal);vec4 q=modelViewMatrix*vec4(position,1.);w=q.xyz;gl_Position=projectionMatrix*q;}',
        fragmentShader: 'varying vec3 p,n,w;uniform vec3 c,uAmb,uSunCol;uniform float uL,uLid;void main(){vec3 q=normalize(p);float sl=length(vec2(q.z*3.6,q.y*.85));float r=length(q.zy);vec3 k=mix(c*1.4,c*vec3(.55,.28,.2),smoothstep(.15,.72,r))*(.8+.4*sin(atan(q.y,q.z)*26.));k*=smoothstep(.30,.40,sl);k*=1.-smoothstep(.62,.74,r);float s=pow(max(dot(normalize(reflect(w,n)),normalize(vec3(.3,.8,.4))),0.),60.);k=k*(uAmb*.35+uSunCol*.06+uL)+s*(uAmb*1.2+uSunCol*.2);if(abs(q.y)>1.-uLid)k=vec3(.01);gl_FragColor=vec4(k,1.);}' });
      for (const s of [1, -1]) { const e = new T.Mesh(new T.SphereGeometry(D.eye[3], 20, 14), this.eyeMat); e.position.set(D.eye[0] * s, D.eye[1] - D.bones.find(b => b[0] === 'head')[3], D.eye[2] - D.bones.find(b => b[0] === 'head')[4]); e.scale.x = s; this.b.head.add(e); }
      /* binici */
      const RD = D.rider, rr = B.bytes(RD.b64), rp = new Int16Array(rr.buffer, 0, RD.nv * 3), g = new T.BufferGeometry(), fp = new Float32Array(rp.length); for (let i = 0; i < rp.length; i++) fp[i] = rp[i] / 10000;
      const rc = new Float32Array(RD.nv * 3), rcb = new Uint8Array(rr.buffer, RD.nv * 9, RD.nv * 3); for (let i = 0; i < rc.length; i++) rc[i] = (rcb[i] / 255) ** 2;
      g.setAttribute('position', new T.BufferAttribute(fp, 3)); g.setAttribute('normal', new T.BufferAttribute(new Int8Array(rr.buffer, RD.nv * 6, RD.nv * 3), 3, true)); g.setAttribute('color', new T.BufferAttribute(rc, 3)); g.setIndex(new T.BufferAttribute(new Uint16Array(rr.buffer, RD.io, RD.nf * 3), 1));
      this.rider = new T.Group(); this.lean = { value: new T.Vector3() };
      const rm = B.patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .78, envMapIntensity: .6 }), { key: 'rider', uniforms: { uLean: this.lean }, vPars: 'uniform vec3 uLean;varying vec3 vR;', vBegin: 'vR=position;{float k=smoothstep(.1,1.1,position.y);transformed.x+=uLean.x*k*k;transformed.z+=uLean.z*k*k;transformed.y-=abs(uLean.x)*k*.12;}', fPars: 'varying vec3 vR;', fColor: 'diffuseColor.rgb*=.75+.5*vn(vR.xy*70.+vR.z*40.);' });
      const rmesh = new T.Mesh(g, rm); rmesh.castShadow = rmesh.receiveShadow = true; this.rider.add(rmesh);
      const cw = 12, ch = 16, cg = new T.PlaneGeometry(1, 1, cw, ch); this.capeU = { uCape: { value: new T.Vector4(0, .5, 0, 0) } };
      const cv = `uniform vec4 uCape;uniform float uTime;varying vec3 vR;vec3 capeP(vec2 q){float t=.5-q.y;float s=q.x*2.;float w=mix(.19,.52,smoothstep(0.,1.,t));float sp=uCape.y;float ph=uTime*(5.+sp*9.);
        float dn=mix(1.25,.38,sp),bk=mix(.18,1.42,sp);vec3 p=vec3(s*w,.80-t*dn-.03*s*s,-.02+t*bk+.10*(1.-s*s)*(1.-t)*.6+.09*smoothstep(0.,.25,t));
        p.y+=t*(.05+.10*sp)*sin(ph-t*6.+s*1.6)+t*.05*sin(ph*1.7-t*9.-s*2.4);p.x+=t*.07*sin(ph*.8-t*4.)-uCape.x*t*.7+uCape.z*(1.-t);return p;}`;
      const cm = B.patch(new T.MeshStandardMaterial({ color: new T.Color(.30, .030, .026), roughness: .82, side: T.DoubleSide, envMapIntensity: .5 }), { key: 'cape', uniforms: this.capeU, vPars: cv, vNormal: '{vec3 a=capeP(position.xy),b=capeP(position.xy+vec2(.02,0.)),c=capeP(position.xy+vec2(0.,.02));objectNormal=normalize(cross(b-a,c-a));}', vBegin: 'transformed=capeP(position.xy);vR=vec3(position.xy,0.);', fPars: 'varying vec3 vR;', fColor: 'diffuseColor.rgb*=.8+.4*vn(vR.xy*vec2(160.,190.));float hem=max(smoothstep(.455,.47,abs(vR.x)),smoothstep(-.465,-.475,vR.y));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.25,.07),hem*.8);' });
      this.cape = new T.Mesh(cg, cm); this.cape.frustumCulled = false; this.cape.castShadow = false; this.cape.receiveShadow = true; this.rider.add(this.cape);
      this.seat = new T.Vector3(0, 1.42, -2.02); this.b.chest.add(this.rider); this.rider.position.copy(this.seat).sub(new T.Vector3(...D.bones[0].slice(2, 5)));
      this.mouth = new T.Object3D(); this.mouth.position.set(0, -.22, -2.05); this.b.head.add(this.mouth);
      this.A = { ph: 0, flap: .3, glide: 0, fold: 0, jaw: 0, legs: 0, look: new T.Vector2(), bank: 0, pitch: 0, perch: 0, roar: 0, blink: 0, yawR: 0, pitR: 0 }; this.lag = []; this.setSkin(skin || 'kizil');
    }
    setSkin(k) { const s = B.SKINS[k] || B.SKINS.kizil, u = this.u; this.skin = k; u.cA.value.set(...s.a); u.cB.value.set(...s.b); u.cBelly.value.set(...s.belly); u.cMem.value.set(...s.mem); u.cGlow.value.set(...s.glow); u.cHorn.value.set(...s.horn); this.eyeMat.uniforms.c.value.set(...s.eye); }
    /* s: {flap 0..1 çırpma gücü, fold 0..1 toplama, speed, yawRate, pitchRate, bank, perch 0..1, fire, lookX, lookY} */
    update(dt, s) {
      const A = this.A, b = this.b, t = B.U.uTime.value, K = Math.sin;
      A.flap = damp(A.flap, s.flap, s.flap > A.flap ? 5 : 2.2, dt); A.fold = damp(A.fold, s.fold, 3.5, dt); A.perch = damp(A.perch, s.perch, 3.2, dt); A.yawR = damp(A.yawR, s.yawRate, 4, dt); A.pitR = damp(A.pitR, s.pitchRate, 4, dt); A.jaw = damp(A.jaw, Math.max(s.fire ? 1 : 0, A.roar > 0 ? 1 : 0), 11, dt); A.roar = Math.max(0, A.roar - dt); A.legs = damp(A.legs, s.legs || 0, 2.6, dt);
      const pw = A.flap, hz = lerp(.42, 1.28, pw) * (1 + .25 * sat(1 - s.speed / 25)); if (pw > .02) A.ph += dt * hz * Math.PI * 2; const ph = A.ph, amp = (.06 + .80 * pw) * (1 - A.perch) * (1 - .8 * A.fold);
      const dn = K(ph), warp = ph + .32 * K(ph + .6);          /* aşağı vuruş hızlı, yukarı daha yavaş */
      const up = Math.max(0, Math.cos(warp)) * sat(pw * 1.3), fo = Math.max(A.fold, A.perch);
      const jit = .012 * K(t * 9.3) + .010 * K(t * 13.7 + 1); this.strokeDown = Math.max(0, -Math.cos(warp)) * pw;
      for (const [S, g] of [['R', 1], ['L', -1]]) {
        const turn = -g * A.yawR * .10, asym = g * A.bank * .05, E = (n, x, y, z) => b[n + S].rotation.set(x, y * g, z * g, 'YZX');
        const fd = .55 * up * (1 - A.perch), F = lerp(fo * .52, 1, A.perch);           /* pike dalışta yarı, tünemede tam toplanır */
        E('hum', .05 - .10 * pw * Math.cos(warp) + A.pitR * .10, -1.02 * F - .20 * fd + turn, lerp(.10 + amp * K(warp) + asym + jit - .10 * A.fold, .52, A.perch));
        E('rad', 0, 2.12 * F + .46 * fd, lerp(-.06 + amp * .42 * K(warp - .75) - .10 * pw, -.30, A.perch));
        E('hand', .02, -2.30 * F - .52 * fd - turn, lerp(amp * .40 * K(warp - 1.35) + .03 + jit, .05, A.perch));
        for (let k = 0; k < 4; k++) { const cl = [0.02, .42, .80, 1.06][k] * F; b['f' + k + 'a' + S].rotation.set(0, g * cl * .92 + g * .05 * fd * k, g * (amp * .22 * K(warp - 1.7 - k * .12) - .02), 'YZX'); b['f' + k + 'b' + S].rotation.set(0, g * -.25 * F, g * (amp * .30 * K(warp - 2.15 - k * .12) - .05 + jit), 'YZX'); }
        const lg = A.legs, sw = .05 * K(t * 1.9 + g);
        E('thigh', lerp(-.95, .22, lg) + sw * (1 - lg) + A.pitR * .15, 0, .10 - .05 * lg); E('shin', lerp(.62, .10, lg), 0, 0); E('foot', lerp(.95, -.18, lg), 0, 0); E('toes', lerp(1.0, -.05 - .35 * A.perch * 0, lg), 0, 0);
      }
      /* omurga: dönüşe ve yunuslamaya gecikmeli kıvrım */
      this.lag.unshift([A.yawR, A.pitR]); if (this.lag.length > 90) this.lag.pop(); const L = d => this.lag[Math.min(this.lag.length - 1, Math.round(d / Math.max(dt, 1 / 120)))] || [0, 0];
      const bob = amp * .11; b.chest.position.y = b.chest.userData.r.y - amp * .55 * K(warp); b.chest.rotation.x = bob * Math.cos(warp) * .7; b.pelvis.rotation.set(-bob * Math.cos(warp - .4) - A.pitR * .10, A.yawR * .10, 0);
      for (let i = 0; i < 8; i++) { const q = L(.05 + i * .085), w = (.018 + .010 * i) * (1 - .6 * A.perch); b['tail' + i].rotation.set(-q[1] * .16 + bob * .55 * K(warp - 1.0 - i * .5) + .5 * w * K(t * .9 - i * .55) + A.perch * [-.20, -.12, .04, .10, .12, .12, .10, .08][i], q[0] * .20 + w * K(t * 1.25 - i * .62), 0); }
      A.look.x = damp(A.look.x, s.lookX || 0, 3, dt); A.look.y = damp(A.look.y, s.lookY || 0, 3, dt);
      for (let i = 0; i < 5; i++) { const w = .018; b['neck' + i].rotation.set(A.pitR * .07 - bob * .32 * Math.cos(warp - .2 * i) + w * K(t * .8 + i) + A.look.y * .15 + A.perch * [.16, .10, -.04, -.12, -.16][i] + (A.roar > 0 ? .05 : 0) - A.fold * .02, -A.yawR * -.11 + w * 1.4 * K(t * .55 + i * .7) - A.look.x * .19, 0); }
      b.head.rotation.set(-A.pitR * .05 + bob * .5 * Math.cos(warp - 1) + A.look.y * .25 - .10 * A.jaw + A.perch * -.10, A.yawR * .16 - A.look.x * .25, A.yawR * .10, 'YXZ'); b.jaw.rotation.x = -.06 - .52 * A.jaw - .035 * (1 + K(t * 1.3)) * (.3 + pw);
      this.u.uBillow.value = lerp(.10, lerp(.62, .10 + .95 * sat(.45 - .75 * Math.cos(warp) * -1), pw), 1 - fo) * (1 - A.perch * .8); this.u.uFlut.value = .02 + .06 * sat(s.speed / 90) + .05 * A.fold * sat(s.speed / 60);
      A.fire = damp(A.fire || 0, s.fire ? 1 : 0, 7, dt); this.u.uFire.value = A.fire * (.8 + .2 * K(t * 31)); this.eyeMat.uniforms.uL.value = .25 + 1.3 * A.fire + .15 * B.U.uNight.value; A.blink -= dt; if (A.blink < -.13) A.blink = 2 + Math.random() * 5; this.eyeMat.uniforms.uLid.value = A.blink < 0 ? 1 : 0;
      this.lean.value.set(damp(this.lean.value.x, -A.yawR * .16, 4, dt), 0, lerp(-.02, -.26, sat(s.speed / 90)) - A.pitR * .06); const c = this.capeU.uCape.value; c.set(A.yawR * .35, damp(c.y, sat(.06 + s.speed / 62), 2.5, dt), this.lean.value.x * .55, 0);
    }
  };
})();
