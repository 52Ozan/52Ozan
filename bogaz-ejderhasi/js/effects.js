/* Parçacıklar: ateş, duman, su serpintisi, kıvılcım + ateş ışığı */
(() => {
  const B = BGZ, T = THREE;
  B.Effects = class {
    constructor(scene, low) {
      const N = this.N = low ? 700 : 1600; this.i = 0; this.p = new Float32Array(N * 4); this.d = new Float32Array(N * 4); this.v = new Float32Array(N * 3); this.life = new Float32Array(N); this.max = new Float32Array(N).fill(1); this.g = new Float32Array(N * 2); this.alive = 0;
      const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.aP = new T.InstancedBufferAttribute(this.p, 4); this.aD = new T.InstancedBufferAttribute(this.d, 4); this.aP.usage = this.aD.usage = T.DynamicDrawUsage; g.setAttribute('aP', this.aP); g.setAttribute('aD', this.aD);
      this.u = { ...B.U, uFI: { value: 1 } };
      this.m = new T.Mesh(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, uniforms: this.u,
        vertexShader: 'attribute vec4 aP,aD;varying vec2 q;varying vec4 vD;varying vec3 vWP;void main(){q=position.xy;vD=aD;float a=aD.y*6.283+aD.x*(aD.y-.5)*3.;vec2 r=mat2(cos(a),-sin(a),sin(a),cos(a))*position.xy*aP.w;vec4 e=viewMatrix*vec4(aP.xyz,1.);e.xy+=r;vWP=aP.xyz;gl_Position=aP.w>0.?projectionMatrix*e:vec4(9.,9.,9.,1.);}',
        fragmentShader: `varying vec2 q;varying vec4 vD;varying vec3 vWP;uniform vec3 uAmb;uniform float uTime,uFI;${B.GLSL_SKY}${B.GLSL_NOISE}
        void main(){float r=length(q);if(r>1.)discard;float t=vD.x,ty=vD.z;float n=fbm2(q*1.7+vD.y*37.+vec2(0.,t*2.2));vec3 c=vec3(0.);float a=0.;float e=smoothstep(1.,.15,r+.75*(n-.45));vec3 lit=uSunCol*.17+uAmb*.33;
          if(ty<.5){float h=(1.-t)*e;float k=sat(h*1.35-.18*n);c=mix(vec3(.9,.09,.012),vec3(1.,.36,.05),smoothstep(.15,.45,k));c=mix(c,vec3(1.,.80,.42),smoothstep(.45,.85,k))*k*k*uFI*4.4;float s=smoothstep(.45,1.,t)*e*.22*(1.-smoothstep(.8,1.,t));c+=lit*.12*s;a=s+k*.55;}
          else if(ty<1.5){a=e*smoothstep(0.,.12,t)*(1.-t)*vD.w;c=(lit*mix(.10,.32,t)+vec3(1.,.33,.07)*uFI*.35*exp(-t*9.))*a;}
          else if(ty<2.5){a=smoothstep(1.,.2,r+.9*(n-.42))*(1.-t)*(1.-t)*vD.w;c=lit*1.05*a;}
          else if(ty<3.5){float k=smoothstep(1.,.0,r);c=vec3(1.,.42,.09)*k*k*(1.-t)*uFI*5.;}
          else{a=e*sin(t*3.14159)*vD.w;c=(lit*.95)*a;}
          vec3 f=bgzFog(vec3(1.),vWP);gl_FragColor=vec4(ty<.5||ty>2.5&&ty<3.5?c:c,a);}` })); this.m.frustumCulled = false; this.m.renderOrder = 8; scene.add(this.m); g.instanceCount = N;
      this.light = new T.PointLight(0xff7a26, 0, 140, 1.6); scene.add(this.light); this.fires = [];
    }
    emit(x, y, z, vx, vy, vz, s, life, ty, a = 1, grow = 1, drag = 1) { const i = this.i = (this.i + 1) % this.N, j = i * 4; this.p[j] = x; this.p[j + 1] = y; this.p[j + 2] = z; this.p[j + 3] = s; this.d[j] = 0; this.d[j + 1] = Math.random(); this.d[j + 2] = ty; this.d[j + 3] = a; this.v[i * 3] = vx; this.v[i * 3 + 1] = vy; this.v[i * 3 + 2] = vz; this.life[i] = life; this.max[i] = life; this.g[i * 2] = grow; this.g[i * 2 + 1] = drag; }
    /* kalıcı yangın */
    fire(x, y, z, size, dur) { const f = { x, y, z, size, t: dur, dur, acc: 0 }; this.fires.push(f); if (this.fires.length > 26) this.fires.shift(); return f; }
    update(dt, ground) {
      const { p, v, d, life, max, g } = this; for (let i = 0; i < this.N; i++) { if (life[i] <= 0) continue; const j = i * 4, k = i * 3; life[i] -= dt; if (life[i] <= 0) { p[j + 3] = 0; continue; } const ty = d[j + 2], dr = Math.exp(-g[i * 2 + 1] * dt); v[k] *= dr; v[k + 1] *= dr; v[k + 2] *= dr; v[k + 1] += dt * (ty < .5 ? 5 : ty < 1.5 ? 2.2 : ty < 2.5 ? -9 : ty < 3.5 ? 1 : 0); p[j] += v[k] * dt; p[j + 1] += v[k + 1] * dt; p[j + 2] += v[k + 2] * dt; p[j + 3] += g[i * 2] * dt; d[j] = 1 - life[i] / max[i];
        if (ty < .5 && (i & 3) === 0 && ground) { const h = ground(p[j], p[j + 2]); if (p[j + 1] < h + .5) { p[j + 1] = h + .6; v[k + 1] = Math.abs(v[k + 1]) * .1; v[k] *= .5; v[k + 2] *= .5; if (Math.random() < .3 && h < .6) this.emit(p[j], .6, p[j + 2], 0, 5 + Math.random() * 3, 0, 2, 1.8, 4, .30, 4, 1); this.hit && this.hit(p[j], h, p[j + 2]); } } }
      const R = Math.random; for (const f of this.fires) { f.t -= dt; f.acc += dt * 16 * Math.min(1, f.t / 3); while (f.acc > 1) { f.acc--; const s = f.size; this.emit(f.x + (R() - .5) * s * 1.6, f.y + R() * s * .4, f.z + (R() - .5) * s * 1.6, (R() - .5) * 2, 3 + R() * 3, (R() - .5) * 2, s * (.5 + R() * .5), .7 + R() * .6, 0, 1, s * .3, .8); if (R() < .30) this.emit(f.x, f.y + s, f.z, 2 + R(), 4 + R() * 2, R(), s * .8, 4 + R() * 2, 1, .5, 2.4, .2); if (R() < .25) this.emit(f.x, f.y + s * .5, f.z, (R() - .5) * 8, 6 + R() * 6, (R() - .5) * 8, .16, 1.6, 3); } } this.fires = this.fires.filter(f => f.t > 0);
      this.aP.needsUpdate = this.aD.needsUpdate = true;
    }
  };
})();
