/* Gökyüzü: fiziksel tek saçılmalı atmosfer -> LUT; güneş/ay, gün döngüsü, ortam ışığı */
(() => {
  const B = BGZ, T = THREE;
  const ATM = `
  vec2 rsi(vec3 r0,vec3 rd,float sr){float b=2.*dot(rd,r0),c=dot(r0,r0)-sr*sr,d=b*b-4.*c;if(d<0.)return vec2(1e5,-1e5);d=sqrt(d);return vec2(-b-d,-b+d)*.5;}
  vec3 atmo(vec3 r,vec3 S,float E){
    const float RP=6371e3,RA=6471e3;const vec3 kR=vec3(5.5e-6,13.0e-6,22.4e-6),kO=vec3(.65e-6,1.88e-6,.085e-6)*1.6;const float kM=9e-6;
    vec3 r0=vec3(0.,RP+300.,0.);vec2 p=rsi(r0,r,RA);p.y=min(p.y,rsi(r0,r,RP).x>0.?rsi(r0,r,RP).x:1e9);
    float ds=p.y/20.,t=0.,oR=0.,oM=0.;vec3 sR=vec3(0),sM=vec3(0);float mu=dot(r,S),g=.78,g2=g*g;
    float pR=.0596831*(1.+mu*mu),pM=.1193662*((1.-g2)*(mu*mu+1.))/(pow(1.+g2-2.*mu*g,1.5)*(2.+g2));
    for(int i=0;i<20;i++){vec3 q=r0+r*(t+ds*.5);float h=length(q)-RP;float dR=exp(-h/8000.)*ds,dM=exp(-h/1200.)*ds;oR+=dR;oM+=dM;
      float js=rsi(q,S,RA).y/8.,jt=0.,jR=0.,jM=0.;for(int j=0;j<8;j++){vec3 w=q+S*(jt+js*.5);float jh=length(w)-RP;jR+=exp(-max(jh,0.)/8000.)*js;jM+=exp(-max(jh,0.)/1200.)*js;jt+=js;}
      float sh=smoothstep(-3500.,2500.,length(q-S*min(dot(q,S),0.))-RP);if(dot(q,S)>0.)sh=1.;
      vec3 a=exp(-(kM*1.1*(oM+jM)+(kR+kO)*(oR+jR)))*sh;sR+=dR*a;sM+=dM*a;t+=ds;}
    vec3 c=E*(pR*kR*sR+pM*kM*sM);float ms=smoothstep(-.10,.42,S.y);vec3 od=1.-exp(-(kR*oR*.9+kM*oM*.5));c+=E*od*mix(vec3(.004,.0055,.0085),vec3(.0215,.0245,.0270),ms)*smoothstep(-.18,.10,S.y);return c;}`;
  const FSQ = B.FSQ = (() => {
    const cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    const m = new T.Mesh(g); m.frustumCulled = false; const s = new T.Scene(); s.add(m);
    return { vs: 'varying vec2 vUv;void main(){vUv=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}', draw(r, mat, rt) { m.material = mat; r.setRenderTarget(rt); r.render(s, cam); } };
  })();

  B.Sky = class {
    constructor(renderer, scene) {
      this.r = renderer; this.scene = scene; this.hour = 18.6; this.day = 1;
      this.lut = new T.WebGLRenderTarget(384, 192, { type: T.HalfFloatType, depthBuffer: false, wrapS: T.RepeatWrapping, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false });
      B.U.uSky.value = this.lut.texture;
      this.lutMat = new T.ShaderMaterial({ vertexShader: FSQ.vs, depthTest: false, depthWrite: false, uniforms: { S: { value: new T.Vector3() }, M: { value: new T.Vector3() }, uN: { value: 0 } },
        fragmentShader: `varying vec2 vUv;uniform vec3 S,M;uniform float uN;${ATM}
        void main(){float a=(vUv.x-.5)*6.2831853,v=vUv.y*2.-1.,y=sign(v)*v*v;float c=sqrt(max(0.,1.-y*y));vec3 d=vec3(cos(a)*c,y,sin(a)*c);vec3 dd=normalize(vec3(d.x,max(d.y,.004),d.z));
        vec3 k=atmo(dd,S,22.);k+=uN*(atmo(dd,M,22.)*.0042*vec3(.75,.9,1.25)+vec3(.0020,.0032,.0062)*(.5+.5*exp(-dd.y*3.))+vec3(.030,.017,.0085)*exp(-dd.y*9.)*.75);
        if(d.y<0.)k*=mix(1.,.45,smoothstep(0.,-.6,d.y));gl_FragColor=vec4(min(k,vec3(60.)),1.);}` });
      /* gök kubbe */
      this.domeMat = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: true, uniforms: { ...B.U, uMoon: { value: new T.Vector3() }, uDisc: { value: 1 }, uC2: { value: 0 }, uStar: { value: new T.Matrix3() } },
        vertexShader: 'varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;}',
        fragmentShader: `varying vec3 vD;uniform vec3 uMoon,uAmb;uniform float uDisc,uTime,uC2;uniform mat3 uStar;${B.GLSL_SKY}${B.GLSL_NOISE}
        void main(){vec3 d=normalize(vD);vec3 c=skyL(d);float m=dot(d,uSunDir);
          float disc=smoothstep(.999955,.999978,m);float lim=sqrt(max(0.,1.-(1.-m)/4.5e-5));c+=uDisc*uSunCol*(disc*(40.+60.*lim)+.9*pow(max(m,0.),900.)+.12*pow(max(m,0.),60.));
          if(uNight>.01&&d.y>0.){vec3 s=uStar*d;vec3 a=abs(s);vec2 q=a.x>a.y&&a.x>a.z?s.yz/a.x+3.*sign(s.x):a.y>a.z?s.xz/a.y+9.*sign(s.y):s.xy/a.z+15.*sign(s.z);q*=90.;vec2 i=floor(q);float h=h21(i);vec2 o=vec2(h21(i+3.1),h21(i+7.7))*.7+.15;
            float st=step(.86,h)*smoothstep(.10,.0,length(fract(q)-o))*pow(h21(i+1.7),6.)*(.75+.25*sin(uTime*3.+h*90.));c+=st*.55*uNight*smoothstep(.02,.35,d.y)*mix(vec3(1.,.82,.65),vec3(.7,.85,1.),h21(i+5.5));
            float mm=dot(d,uMoon);float md=smoothstep(.99990,.999925,mm);vec3 tx=normalize(cross(uMoon,vec3(0,1,0))),ty=cross(tx,uMoon);vec2 mp=vec2(dot(d,tx),dot(d,ty))*75.;c+=uNight*(md*vec3(.62,.60,.54)*(.55+.6*fbm2(mp*2.6+4.))+vec3(.05,.06,.08)*pow(max(mm,0.),420.));}
          /* düşük kalitede hacimsel yerine düz bulut katmanı */
          if(uC2>.01&&d.y>.01){vec2 p=cameraPosition.xz*.00030+d.xz/(d.y+.05)*.40+vec2(uTime*.0022,0.);float n=fbm2(p*1.5)*.60+fbm2(p*4.1+7.)*.28+vn(p*15.)*.12,n2=fbm2(p*1.5+uSunDir.xz*.16)*.60+fbm2(p*4.1+7.+uSunDir.xz*.30)*.28+.06;float k=smoothstep(.66-uC2*.30,.80-uC2*.24,n);float l=clamp(.55+(n-n2)*3.2-k*.18,0.,1.);
            vec3 cc=uSunCol*mix(.035,.150,l)*(1.+1.8*pow(max(m,0.),10.))+uAmb*.24;c=mix(c,mix(skyL(vec3(d.x,.05,d.z)),cc,smoothstep(.01,.22,d.y)),k*.92*smoothstep(.01,.12,d.y));}
          gl_FragColor=vec4(c,1.);}` });
      this.dome = new T.Mesh(new T.IcosahedronGeometry(100, 3), this.domeMat); this.dome.frustumCulled = false; this.dome.renderOrder = -10; this.dome.matrixAutoUpdate = false; scene.add(this.dome);
      /* ışıklar */
      this.sunN = new T.DirectionalLight(0xffffff, 3); this.sunF = new T.DirectionalLight(0xffffff, 3);
      for (const [l, s, near, far, bias, nb] of [[this.sunN, 2048, 1, 400, -.0009, .07], [this.sunF, 2048, 1, 6000, -.0006, .6]]) {
        l.castShadow = true; l.shadow.mapSize.set(s, s); l.shadow.camera.near = near; l.shadow.camera.far = far; l.shadow.bias = bias; l.shadow.normalBias = nb; l.shadow.radius = 1.6; scene.add(l, l.target);
      }
      this.hemi = new T.HemisphereLight(0xffffff, 0x444444, 1); scene.add(this.hemi);
      this.pm = new T.PMREMGenerator(renderer); this.envScene = new T.Scene(); this.envMat = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: B.U, vertexShader: 'varying vec3 vD;void main(){vD=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader: `varying vec3 vD;${B.GLSL_SKY}void main(){vec3 d=normalize(vD);vec3 c=skyL(d);if(d.y<0.)c=mix(c,skyL(vec3(d.x,.12,d.z))*.42,smoothstep(0.,-.25,d.y));gl_FragColor=vec4(min(c,vec3(12.)),1.);}` });
      this.envScene.add(new T.Mesh(new T.SphereGeometry(50, 24, 16), this.envMat)); this.lastEnv = -99; this.lastLut = -99;
      this.sun = new T.Vector3(); this.moon = new T.Vector3(); this.exposure = 1;
      this.setHour(this.hour, true);
    }
    /* 41°K, haziran başı: gerçek güneş yörüngesi. +x doğu, -z kuzey */
    dir(h, dec, out) { const la = 41.05 * Math.PI / 180, H = (h - 13.05) * Math.PI / 12, s = Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(H), e = -Math.cos(dec) * Math.sin(H), n = Math.cos(la) * Math.sin(dec) - Math.sin(la) * Math.cos(dec) * Math.cos(H); return out.set(e, s, -n).normalize(); }
    trans(y) { /* güneş ışığının yer seviyesindeki geçirgenliği */ const z = Math.max(y, -.06), m = 1 / (Math.max(z, 0) + .50572 * Math.pow(6.07995 + Math.max(Math.asin(z) * 57.3, -4), -1.6364)); const k = [.044 + .02 + .013, .104 + .02 + .037, .18 + .02 + .003]; return k.map(v => Math.exp(-v * Math.min(m, 38)) * B.ss(-.055, .012, y)); }
    setHour(h, force) {
      h = (h + 24) % 24; this.hour = h; const U = B.U;
      this.dir(h, .38, this.sun); this.dir(h + 11.2, -.05, this.moon);
      const y = this.sun.y, t = this.trans(y), night = 1 - B.ss(-.16, .03, y); this.night = night; U.uNight.value = night;
      const moonlit = y < -.055; U.uSunDir.value.copy(moonlit ? this.moon : this.sun); if (moonlit && this.moon.y < .12) U.uSunDir.value.y = .12, U.uSunDir.value.normalize();
      const L = moonlit ? [.066, .088, .130].map(v => v * B.ss(-.055, -.12, y)) : t.map(v => v * 21); U.uSunCol.value.set(...L); this.domeMat.uniforms.uDisc.value = moonlit ? 0 : 1; this.domeMat.uniforms.uMoon.value.copy(this.moon);
      const mx = Math.max(...L, 1e-4); for (const l of [this.sunN, this.sunF]) { l.color.setRGB(L[0] / mx, L[1] / mx, L[2] / mx); l.intensity = mx; }
      const dl = B.ss(-.16, .35, y), tw = B.ss(-.2, .02, y) * (1 - B.ss(.02, .35, y));
      const sky = [.020 + 1.15 * dl + .16 * tw, .028 + 1.75 * dl + .17 * tw, .050 + 2.75 * dl + .30 * tw]; U.uAmb.value.set(...sky);
      this.hemi.color.setRGB(sky[0] / 3, sky[1] / 3, sky[2] / 3); this.hemi.groundColor.setRGB(...[0, 1, 2].map(i => (sky[i] * .22 + L[i] * Math.max(y, .02) * .11 + night * [.035, .022, .012][i]) / 3)); this.hemi.intensity = 3 * 1.35;
      /* göz uyumu */
      const key = [[-.3, 3.3], [-.12, 2.2], [-.05, .95], [.0, .52], [.08, .30], [.2, .20], [.45, .148], [1, .125]]; let e = key[0][1]; for (let i = 1; i < key.length; i++) if (y >= key[i - 1][0]) e = B.lerp(key[i - 1][1], key[i][1], B.sat((y - key[i - 1][0]) / (key[i][0] - key[i - 1][0]))); this.exposure = e * (2 + .8 * B.sat((y - .02) / .2));
      const c = Math.cos(h * .26), s = Math.sin(h * .26); this.domeMat.uniforms.uStar.value.set(c, 0, s, s * .65, .755, -c * .65, -s * .755, .65, c * .755);
      if (force || Math.abs(h - this.lastLut) > .012) { this.lastLut = h; const u = this.lutMat.uniforms; u.S.value.copy(this.sun); u.M.value.copy(this.moon); u.uN.value = night; FSQ.draw(this.r, this.lutMat, this.lut); this.r.setRenderTarget(null); }
      if (force || Math.abs(h - this.lastEnv) > .22) { this.lastEnv = h; if (this.env) this.env.dispose(); this.env = this.pm.fromScene(this.envScene, 0, 1, 100); this.scene.environment = this.env.texture; }
    }
    /* gölge kameralarını oyuncuya yapıştır (doku hücresine yaslayarak titremeyi önler) */
    follow(p, half) {
      const d = B.U.uSunDir.value;
      for (const [l, hs, dist] of [[this.sunN, 21, 180], [this.sunF, half, 2600]]) {
        const c = l.shadow.camera; if (c.right !== hs) { c.left = c.bottom = -hs; c.right = c.top = hs; c.updateProjectionMatrix(); }
        const q = 2 * hs / l.shadow.mapSize.x * 4; const x = Math.round(p.x / q) * q, y = Math.round(p.y / q) * q, z = Math.round(p.z / q) * q; const P = hs < 30 ? p : { x, y, z };
        l.target.position.set(P.x, P.y, P.z); l.position.set(P.x + d.x * dist, P.y + d.y * dist, P.z + d.z * dist); l.target.updateMatrixWorld(); l.updateMatrixWorld();
      }
    }
  };
})();
