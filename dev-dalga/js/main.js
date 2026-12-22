/* Sahne, kamera, püskürme, oyun akışı */
(() => {
  const { Ride, bot, SPOTS } = Surf, { clamp, mix, smooth } = Wave, V3 = THREE.Vector3, $ = id => document.getElementById(id);
  const DEV = window.DEV || {}, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const LOOK = {
    resif: { zen: [.055, .20, .52], hor: [.50, .74, .88], sun: [3.5, 3.2, 2.7], deep: [.002, .040, .072], scat: [.03, .52, .50], cover: .46, cirrus: .35, cA: [.75, .85, .95], cB: [.33, .45, .58], fog: 1.1e-4, over: 0, exp: .80, tint: [1, 1, .98], rock: [.12, .10, .08], green: [.035, .11, .03], sat: 1.12, rough: .75, coast: 1.5 },
    derin: { zen: [.045, .13, .36], hor: [.66, .70, .74], sun: [4.6, 3.35, 2.1], deep: [.003, .026, .058], scat: [.03, .44, .47], cover: .50, cirrus: .6, cA: [.72, .72, .78], cB: [.27, .33, .45], fog: 1.7e-4, over: 0, exp: .80, tint: [1.02, 1, .97], rock: [.16, .10, .07], green: [.07, .11, .035], sat: 1.1, rough: .95, coast: 1 },
    kanyon: { zen: [.06, .16, .40], hor: [.98, .66, .40], sun: [5.6, 3.15, 1.5], deep: [.004, .024, .036], scat: [.045, .40, .38], cover: .58, cirrus: .8, cA: [.80, .58, .50], cB: [.20, .21, .33], fog: 2.6e-4, over: 0, exp: .84, tint: [1.03, 1, .95], rock: [.22, .15, .10], green: [.10, .11, .05], sat: 1.16, rough: 1.1, coast: .7 },
    sinirsiz: { zen: [.035, .06, .115], hor: [.40, .47, .50], sun: [3.4, 3.1, 2.5], deep: [.003, .020, .029], scat: [.05, .37, .34], cover: .68, cirrus: .9, cA: [.42, .47, .52], cB: [.09, .115, .15], fog: 3.4e-4, over: .35, exp: .98, tint: [.97, 1, 1.03], rock: [.06, .06, .065], green: [.045, .06, .045], sat: .98, rough: 1.2, coast: 1.2 }
  };
  const BRIEF = {
    resif: 'Sığ resifin üstünde kalın, camsı tüp. Kısa ama affetmez.', derin: 'Açık deniz dalgası. Uzun duvar, geniş tüp, dengeli başlangıç.',
    kanyon: 'Gün batımında on katlı bina. Hız 80 km/s’yi geçer.', sinirsiz: '12 metreden başlar ve durmadan büyür. Bitiş yok.'
  };
  const mobile = matchMedia('(pointer: coarse)').matches;
  const Q = Object.assign({ rows: mobile ? 210 : 330, parts: mobile ? 1100 : 2600, skyW: mobile ? 1536 : 2048, steps: mobile ? 26 : 44, msaa: mobile ? 2 : 4, body: mobile ? .019 : .0145, scale: 1, maxDpr: mobile ? 1.6 : 1.75 }, DEV.q);

  let gl; try { gl = new THREE.WebGLRenderer({ canvas: $('gl'), antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!DEV.q }); } catch (e) { }
  if (!gl || !gl.capabilities.isWebGL2) { $('load').innerHTML = '<p>Bu oyun WebGL2 istiyor. Tarayıcını güncelle ya da donanım hızlandırmayı aç.</p>'; return; }
  gl.autoClear = false; gl.setPixelRatio(1);
  const cam = new THREE.PerspectiveCamera(62, 1, .12, 16000), scene = new THREE.Scene();
  const U = {}; for (const k of ['uSky', 'uNt', 'uFt', 'uA', 'uB', 'uC']) U[k] = { value: null };
  for (const k of ['uSun', 'uSunCol', 'uCam', 'uDeep', 'uScat', 'uZen', 'uHor', 'uCloudA', 'uCloudB', 'uRock', 'uGreen', 'uSurf', 'uSurfN', 'uSurfD', 'uTint']) U[k] = { value: new V3() };
  for (const k of ['uTime', 'uH', 'uPeel', 'uFlow', 'uFogD', 'uMist', 'uSC', 'uChop', 'uRough', 'uLb', 'uOverc', 'uCover', 'uCirrus']) U[k] = { value: 0 };
  U.uShade = { value: 1 }; U.uSteps = { value: Q.steps }; U.uSMIN = { value: Wave.SMIN }; U.uSMAX = { value: Wave.SMAX }; U.uInvVP = { value: new THREE.Matrix4() };
  const mat = (vs, fs, o) => { const m = new THREE.ShaderMaterial(Object.assign({ vertexShader: vs, fragmentShader: fs, uniforms: Object.assign({}, U, (o || {}).u) }, (o || {}).m)); return m; };

  /* tam ekran geçişleri */
  const qs = new THREE.Scene(), qc = new THREE.Camera(), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); quad.frustumCulled = false; qs.add(quad);
  const pass = (m, rt) => { quad.material = m; gl.setRenderTarget(rt || null); gl.render(qs, qc); };
  const pm = (fs, u) => new THREE.ShaderMaterial({ vertexShader: GL.quad, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false });
  const HF = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false };
  function bakeTex(fs, n) { const t = new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: Math.min(8, gl.capabilities.getMaxAnisotropy()) }); pass(pm(fs, {}), t); return t.texture; }
  const skyRT = new THREE.WebGLRenderTarget(Q.skyW, Q.skyW / 4, Object.assign({}, HF, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping }));
  const skyMat = pm(GL.skyBake, U);

  /* su ağı */
  const waterGeo = (() => {
    const cols = []; for (let i = -14; i < Wave.NU + 14; i++) cols.push(i); const nr = Q.rows, p = new Float32Array(cols.length * nr * 3), id = new Uint32Array((cols.length - 1) * (nr - 1) * 6); let o = 0;
    for (let j = 0; j < nr; j++) for (const c of cols) { p[o++] = c; p[o++] = -1 + 2 * j / (nr - 1); p[o++] = 0; } o = 0; const n = cols.length;
    for (let j = 0; j < nr - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i; id[o++] = a; id[o++] = a + 1; id[o++] = a + n; id[o++] = a + 1; id[o++] = a + n + 1; id[o++] = a + n; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(new THREE.BufferAttribute(id, 1)); return g;
  })();
  const water = new THREE.Mesh(waterGeo, mat(GL.waterVS, GL.waterFS, { m: { side: THREE.DoubleSide } })); water.frustumCulled = false; scene.add(water);
  const bg = new THREE.Mesh(quad.geometry, mat(GL.quad, GL.bg, { m: { depthWrite: false, depthFunc: THREE.LessEqualDepth } })); bg.frustumCulled = false; bg.renderOrder = 5; scene.add(bg);

  /* sörfçü ve araçlar */
  const mats15 = () => Array.from({ length: 15 }, () => new THREE.Matrix4());
  const obj = (geo, kind, extra) => { const m = new THREE.Mesh(geo, mat(GL.objVS, GL.objFS, { u: extra, m: { side: THREE.DoubleSide, defines: Object.assign({ KIND: kind }, kind === 0 ? { SKIN: 1 } : {}) } })); m.frustumCulled = false; scene.add(m); return m; };
  let man, board, ski, skiMan, B1 = mats15(), B2 = mats15();
  let coast;
  function makeCoast(look) {
    if (coast) { scene.remove(coast); coast.geometry.dispose(); }
    const NA = 420, NR = 26, p = [], id = [], h = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
    const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, f = t => t * t * (3 - 2 * t), k = (u, v) => h(u + v * 57.3); return mix(mix(k(i, j), k(i + 1, j), f(a)), mix(k(i, j + 1), k(i + 1, j + 1), f(a)), f(b)); };
    const rf = (x, y) => { let s = 0, a = .5; for (let i = 0; i < 6; i++) { s += a * (1 - Math.abs(2 * vn(x, y) - 1)); x = x * 2.03 + 9; y = y * 2.03 + 4; a *= .5; } return s; };
    for (let i = 0; i <= NA; i++) { const t = i / NA, an = mix(-.05, Math.PI * 1.02, t), env = smooth(0, .09, t) * (1 - smooth(.86, .99, t)) * (1 - .55 * smooth(.35, .9, t)); for (let j = 0; j <= NR; j++) { const q = j / NR, r = 1500 + 2600 * q * q + 260 * vn(an * 5, 3), x = Math.cos(an) * r, z = Math.sin(an) * r, m = rf(x / 900 + 4, z / 900 + 2); p.push(x, -4 + (smooth(0, .06, q) * 38 + Math.pow(m, 2.2) * 620 * smooth(.02, .7, q)) * env * look.coast, z); } }
    for (let i = 0; i < NA; i++) for (let j = 0; j < NR; j++) { const a = i * (NR + 1) + j, b = a + NR + 1; id.push(a, b, a + 1, a + 1, b, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(id); g.computeVertexNormals(); coast = obj(g, 3);
  }

  /* püskürme havuzu */
  const NP = Q.parts, P = { x: new Float32Array(NP * 3), v: new Float32Array(NP * 3), a: new Float32Array(NP), life: new Float32Array(NP), s0: new Float32Array(NP), s1: new Float32Array(NP), al: new Float32Array(NP), ty: new Float32Array(NP), sd: new Float32Array(NP), i: 0 };
  P.life.fill(1); P.a.fill(2);
  const pg = new THREE.InstancedBufferGeometry(); pg.setAttribute('position', quad.geometry.attributes.position); pg.setIndex(quad.geometry.index);
  const aP = new THREE.InstancedBufferAttribute(new Float32Array(NP * 4), 4), aQ = new THREE.InstancedBufferAttribute(new Float32Array(NP * 4), 4), aV = new THREE.InstancedBufferAttribute(new Float32Array(NP * 3), 3);
  [aP, aQ, aV].forEach(a => a.setUsage(THREE.DynamicDrawUsage)); pg.setAttribute('aP', aP); pg.setAttribute('aQ', aQ); pg.setAttribute('aV', aV); pg.instanceCount = 0;
  const blend = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
  const parts = new THREE.Mesh(pg, mat(GL.partVS, GL.partFS, { u: { uShade: { value: 1 } }, m: blend })); parts.frustumCulled = false; parts.renderOrder = 20; scene.add(parts);
  const rnd = (a, b) => a + Math.random() * (b - a);
  // tür: 0 sis, 1 serpinti, 2 damla
  function puff(ty, x, y, z, vx, vy, vz, life, s0, s1, al) { const i = P.i = (P.i + 1) % NP, k = i * 3; P.x[k] = x; P.x[k + 1] = y; P.x[k + 2] = z; P.v[k] = vx; P.v[k + 1] = vy; P.v[k + 2] = vz; P.a[i] = 0; P.life[i] = life; P.s0[i] = s0; P.s1[i] = s1; P.al[i] = al; P.ty[i] = ty; P.sd[i] = Math.random(); }
  function stepParts(dt, wx, wz) {
    let n = 0; for (let i = 0; i < NP; i++) {
      const t = (P.a[i] += dt) / P.life[i]; if (t >= 1) continue; const k = i * 3, ty = P.ty[i], dr = 1 - Math.exp(-dt * (ty === 0 ? 1.1 : ty === 1 ? .6 : .12));
      P.v[k] += (wx - P.v[k]) * dr; P.v[k + 1] += (0 - P.v[k + 1]) * dr - (ty === 0 ? 1.1 : ty === 1 ? 5.5 : 9.8) * dt; P.v[k + 2] += (wz - P.v[k + 2]) * dr;
      for (let c = 0; c < 3; c++) P.x[k + c] += P.v[k + c] * dt; if (P.x[k + 1] < -1) { P.a[i] = 99; continue; }
      const o = n * 4; aP.array[o] = P.x[k]; aP.array[o + 1] = P.x[k + 1]; aP.array[o + 2] = P.x[k + 2]; aP.array[o + 3] = mix(P.s0[i], P.s1[i], Math.sqrt(t));
      aQ.array[o] = P.al[i] * Math.min(1, t * 9) * (1 - t) * (1 - t * .3); aQ.array[o + 1] = P.sd[i]; aQ.array[o + 2] = ty; aV.array[n * 3] = P.v[k]; aV.array[n * 3 + 1] = P.v[k + 1]; aV.array[n * 3 + 2] = P.v[k + 2]; n++;
    }
    pg.instanceCount = n; aP.needsUpdate = aQ.needsUpdate = aV.needsUpdate = true;
  }

  /* iz */
  const NW = 80, wake = [], wg = new THREE.BufferGeometry(), wp = new Float32Array(NW * 6), wt = new Float32Array(NW * 6);
  wg.setAttribute('position', new THREE.BufferAttribute(wp, 3)); wg.setAttribute('aT', new THREE.BufferAttribute(wt, 3)); { const id = []; for (let i = 0; i < NW - 1; i++) { const a = i * 2; id.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } wg.setIndex(id); }
  const wakeM = new THREE.Mesh(wg, mat(GL.wakeVS, GL.wakeFS, { m: Object.assign({ side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 }, blend) })); wakeM.frustumCulled = false; wakeM.renderOrder = 10; scene.add(wakeM);

  /* durum */
  let spot = 'derin', T, R, mode = 'load', paused = false, camMode = 0, tw = 0, slow = 1, wet = 0, shake = 0, under = 0, spit = 5, spitT = 0, emitC = {}, menuCam = 0, menuT = 0, overT = 0, wakeAcc = 0, wakeLen = 0, look, seed = 1, skiS = 6;
  const s7 = new Float64Array(7), cp = new V3(), ct = new V3(), cu = new V3(0, 1, 0), hd = new V3(1, 0, 0), nm = new V3(0, 1, 0), sway = { x: 0, y: 0 };
  let best = {}; try { best = JSON.parse(localStorage.getItem('devdalga') || '{}') || {}; } catch (e) { }
  const inp = { steer: 0, tuck: false, stall: false }, keys = {}, touch = { steer: 0, tuck: false, stall: false };

  function setLook(id) {
    look = LOOK[id]; const S = SPOTS[id]; U.uSun.value.set(...S.sun).normalize(); U.uSunCol.value.set(...look.sun); U.uDeep.value.set(...look.deep); U.uScat.value.set(...look.scat);
    U.uZen.value.set(...look.zen); U.uHor.value.set(...look.hor); U.uCloudA.value.set(...look.cA); U.uCloudB.value.set(...look.cB); U.uCover.value = look.cover; U.uCirrus.value = look.cirrus; U.uFogD.value = look.fog; U.uOverc.value = look.over;
    U.uRock.value.set(...look.rock); U.uGreen.value.set(...look.green); U.uTint.value.set(...look.tint); U.uRough.value = look.rough; U.uChop.value = S.chop;
  }
  const next = () => new Promise(r => DEV.q ? setTimeout(r, 0) : requestAnimationFrame(() => r()));
  async function loadSpot(id, prog) {
    spot = id; setLook(id); const old = [U.uA.value, U.uB.value, U.uC.value]; T = Wave.build(SPOTS[id]);
    ['A', 'B', 'C'].forEach(k => { const t = new THREE.DataTexture(T[k], Wave.NU, Wave.NS, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; U['u' + k].value = t; }); old.forEach(t => t && t.dispose()); U.uLb.value = T.ph(0).Lb;
    // gökyüzünü şerit şerit pişir ki telefonlar takılmasın
    const h = Q.skyW / 4, st = Q.skyW / 32; skyRT.scissorTest = true; skyRT.texture.generateMipmaps = false;
    for (let y = 0; y < h; y += st) { if (y + st >= h) skyRT.texture.generateMipmaps = true; skyRT.scissor.set(0, y, Q.skyW, st); pass(skyMat, skyRT); prog && prog((y + st) / h); await next(); }
    skyRT.scissorTest = false; U.uSky.value = skyRT.texture; makeCoast(look); newRide();
  }
  function newRide() { R = new Ride(T, ++seed * 1.37); wake.length = 0; P.a.fill(1e9); cp.set(0, 0, 0); under = 0; slow = 1; wet = 0; spit = 6; skiS = 2.6; snapCam = true; for (let i = 0; i < 260; i++) { emit(1 / 60); stepParts(1 / 60, -R.vp(), -.55 * Math.sqrt(9.81 * R.H)); } }
  let snapCam = true;

  /* yayıcılar */
  const rate = (k, n, dt) => { emitC[k] = (emitC[k] || 0) + n * dt; const m = emitC[k] | 0; emitC[k] -= m; return m; };
  function emit(dt) {
    const H = R.H, c = Math.sqrt(9.81 * H), Lb = U.uLb.value, tube = R.p.tube, den = NP / 2600, ts = Math.sqrt(H / 12);
    for (let n = rate('lip', 170 * den / ts, dt); n--;) { const s = -Math.random() * Lb * 1.05, a = clamp(-s / Lb, 0, 1); Wave.sample(T, Wave.TIP, s, s7); const d = Math.random() < .45; puff(d ? 2 : 1, s * H, s7[1] * H, s7[0] * H + rnd(-.01, .02) * H, rnd(-.05, .05) * c, -1.15 * a * c + rnd(0, .15) * c, rnd(.4, .66) * c, rnd(.5, 1.3) * ts, H * (d ? .006 : .018), H * (d ? .008 : .06), d ? .9 : .38); }
    for (let n = rate('crest', 105 * den / ts, dt); n--;) { const s = rnd(-2.6, 1.7) * (Math.random() < .5 ? .6 : 1); Wave.sample(T, Wave.CREST - 6, s, s7); const w = 1 - smooth(.3, 1.8, s); if (Math.random() > w + .1) continue; puff(Math.random() < .3 ? 1 : 0, s * H, s7[1] * H, s7[0] * H, rnd(-.1, .1) * c, rnd(.10, .34) * c, rnd(-.5, -.1) * c, rnd(1.2, 2.7) * ts, H * .03, H * rnd(.12, .27), rnd(.06, .22)); }
    for (let n = rate('hit', 260 * den / ts, dt); n--;) { const s = -Lb * .93 - Math.pow(Math.random(), 1.6) * (tube + 1.6), z = T.p.throwW + .2 + rnd(-.05, .5), k = Math.random(); puff(k < .5 ? 0 : k < .8 ? 1 : 2, s * H, rnd(0, .1) * H, z * H, rnd(-.2, .28) * c, rnd(.15, .82) * c * (k < .5 ? .75 : 1.1), rnd(-.05, .5) * c, rnd(.8, 2.1) * ts, H * (k < .8 ? .05 : .008), H * (k < .5 ? rnd(.24, .52) : k < .8 ? .2 : .01), k < .5 ? rnd(.2, .45) : .5); }
    for (let n = rate('bore', 95 * den / ts, dt); n--;) { const s = -Lb - tube - rnd(0, 5.5); Wave.sample(T, rnd(60, 175), s, s7); puff(Math.random() < .6 ? 0 : 1, s * H, s7[1] * H, s7[0] * H, 0, rnd(.1, .5) * c, rnd(0, .35) * c, rnd(.9, 2) * ts, H * .07, H * rnd(.15, .34), rnd(.12, .3)); }
    // tüpün püskürmesi
    spit -= dt; if (spit < 0) { spit = rnd(6, 11) * ts; spitT = .55 * ts; if (mode === 'play' && Math.abs(R.sig) < 3) Sound.hit(500, .5, 1.1, 'w'); }
    if (spitT > 0) { spitT -= dt; for (let n = rate('spit', 240 * den / ts, dt); n--;) { const a = rnd(0, 6.28), r = Math.sqrt(Math.random()) * .2; puff(Math.random() < .6 ? 0 : 1, -(Lb + tube * .4) * H, (.42 + Math.sin(a) * r) * H, (.33 + Math.cos(a) * r) * H, rnd(1.5, 2.6) * c, rnd(-.05, .16) * c, rnd(0, .22) * c, rnd(.8, 1.7) * ts, H * .05, H * rnd(.16, .3), rnd(.1, .3)); } }
    if (R.state === 'ride') {
      const sp = R.speed, tn = Math.abs(R.turn) * clamp(sp / 12, 0, 2), b = R.pos, n = R.n, sd = Surf.vec.cross(n, R.d), sg = R.turn > 0 ? -1 : 1, r = R.r;
      for (let k = rate('board', (18 + 150 * tn * tn + 60 * R.stall) * den, dt); k--;) { const o = rnd(-1.3, .1), q = rnd(.35, 1) * (1.2 + tn * 3.4), t = Math.random(); const w = [0, 1, 2].map(i => R.v[i] - r[i]); puff(t < .5 ? 2 : t < .86 ? 1 : 0, b[0] + R.d[0] * o + sd[0] * sg * .22, b[1] + R.d[1] * o + sd[1] * sg * .22 + .04, b[2] + R.d[2] * o + sd[2] * sg * .22, mix(R.v[0], w[0], .45) + sd[0] * sg * q + n[0] * q * rnd(.3, 1), mix(R.v[1], w[1], .45) + sd[1] * sg * q + n[1] * q * rnd(.3, 1), mix(R.v[2], w[2], .45) + sd[2] * sg * q + n[2] * q * rnd(.3, 1), rnd(.35, 1.0), t < .5 ? .016 : .06, t < .5 ? .022 : rnd(.25, .6), t < .5 ? .9 : .3); }
    }
    if (ski.visible) for (let n = rate('ski', 50 * den, dt); n--;) puff(Math.random() < .5 ? 1 : 2, ski.position.x - 1.5, ski.position.y + .3, ski.position.z + rnd(-.3, .3), rnd(-5, -2), rnd(2, 5), rnd(-1, 1), rnd(.5, 1), .06, .35, .4);
  }
  function burst(n, k) { const H = R.H, b = R.pos; for (let i = 0; i < n * NP / 2600; i++) { const t = Math.random(), a = rnd(0, 6.28), v = rnd(1, 7) * k; puff(t < .45 ? 2 : t < .8 ? 1 : 0, b[0], b[1] + .1, b[2], R.v[0] * .5 + Math.cos(a) * v, rnd(1, 6) * k, R.v[2] * .5 + Math.sin(a) * v, rnd(.6, 1.6), t < .45 ? .025 : .2, t < .45 ? .03 : rnd(.8, 2.2) * k, t < .45 ? .9 : .4); } }

  /* sörfçüyü yerleştir */
  const O = new V3(), axis = new V3(), F = new V3(), N = new V3(), S = new V3(), bm = new THREE.Matrix4(); let grab = 0, drag = 0, crouch = .3, head = new V3();
  function placeSurfer(dt) {
    const wipe = R.state === 'wipe', air = R.state === 'air', t = R.time;
    N.set(...R.n); O.set(...R.pos); F.set(...R.d);
    if (R.state === 'ride') O.addScaledVector(N, Wave.chop(R.pos[0] + R.peel, R.arc * R.H - R.flow, U.uChop.value) * .9 + .02);
    if (wipe) { const a = R.afterT * 5.2; N.set(Math.sin(a), Math.cos(a), Math.sin(a * .7) * .6).normalize(); F.set(Math.cos(a), -Math.sin(a), .3).addScaledVector(N, 0); O.y += .3; }
    F.addScaledVector(N, -F.dot(N)).normalize();
    // beden görünür yerçekimine göre durur, tahta kıyı rayını suya gömer
    axis.copy(N).multiplyScalar(wipe ? 1 : .42); if (!wipe) axis.y += .72; axis.addScaledVector(F, -axis.dot(F) * .8).normalize();
    if (!wipe) { N.multiplyScalar(.78); N.y += .24; N.addScaledVector(F, -F.dot(N)).normalize(); N.applyAxisAngle(F, clamp(R.lean, -1, 1) * (air ? .2 : .42)); } S.crossVectors(F, N);
    crouch += ((wipe ? .5 : clamp(.32 + .55 * R.tuck + (R.barrel ? .28 : 0) + Math.abs(R.lean) * .16 + (air ? .3 : 0) + clamp((R.g - 1) * .07, -.1, .25), 0, 1)) - crouch) * Math.min(1, dt * 8);
    drag += (((R.barrel || R.stall > .3) && !air && !wipe ? 1 : 0) - drag) * Math.min(1, dt * 5); grab += ((air && R.airT > .15 ? 1 : 0) - grab) * Math.min(1, dt * 7);
    const deck = O.clone().addScaledVector(N, .07);
    head.copy(Body.pose({ O: deck, F, U: N, A: axis, R: S, crouch, lean: R.lean, drag, grab, t, shake: clamp(1 - R.balance, 0, 1) + (R.shake || 0) * .5, flail: wipe ? 1 : 0 }, B1));
    if (wipe) { const o = O.clone().add(new V3(Math.sin(t * 2) * 1.2 + 1.2, .5 + Math.sin(t * 3) * .4, 1.1)); bm.makeBasis(S, F, N).setPosition(o); if (bm.determinant() < 0) bm.makeBasis(F, N, S).setPosition(o); } else bm.makeBasis(F, N, S).setPosition(deck);
    board.matrixAutoUpdate = false; board.matrix.copy(bm); board.matrixWorldNeedsUpdate = true;
    // yerel ışık
    let sh = 1; if (R.state === 'ride') { const j = Math.round((R.sig - Wave.SMIN) / (Wave.SMAX - Wave.SMIN) * (Wave.NS - 1)), o = (clamp(j, 0, Wave.NS - 1) * Wave.NU + Math.round(R.u)) * 4; sh = clamp(.22 + .5 * T.C[o + 1] + .55 * T.C[o], 0, 1); }
    U.uShade.value += (sh - U.uShade.value) * Math.min(1, dt * 6);
    U.uSurf.value.copy(O); U.uSurfN.value.copy(N); U.uSurfD.value.copy(F); if (R.state !== 'ride') U.uSurf.value.y -= 999;
    // jet ski kanalda bekler
    skiS += (3.1 + .5 * Math.sin(R.time * .3) + Math.max(0, R.sig) * .5 - skiS) * dt * .5; const sx = Math.max(skiS * R.H, R.pos[0] + 16), sz = 2.5 * R.H + 6; Wave.sample(T, 6, sx / R.H, s7);
    const ph = R.time * 2.1; ski.position.set(sx, .05 + .22 * Math.sin(ph), sz); ski.rotation.set(.05 * Math.sin(ph * .7), .12 * Math.sin(R.time * .4), .07 * Math.cos(ph)); ski.updateMatrix();
    const e = ski.matrix.elements; Body.pose({ O: new V3(sx, ski.position.y + .3, sz), F: new V3(e[0], e[1], e[2]), U: new V3(e[4], e[5], e[6]), R: new V3(e[8], e[9], e[10]), crouch: 0, lean: 0, t: R.time, sit: true }, B2);
    // iz: suyla birlikte yukarı ve geriye taşınır
    const c = Math.sqrt(9.81 * R.H), life = 2.2 * Math.sqrt(R.H / 10); wakeAcc += dt;
    if (R.state === 'ride' && wakeAcc > .035) { wakeAcc = 0; wakeLen += R.speed * .035; wake.unshift({ u: R.u, s: R.sig, t: 0, l: wakeLen, k: clamp(.26 + Math.abs(R.turn) * .5 + R.stall * .3, 0, .95), d: [...S.toArray()] }); if (wake.length > NW) wake.pop(); }
    let nW = 0; for (const w of wake) {
      w.t += dt; Wave.sample(T, w.u, w.s, s7); const y = s7[1], a0 = s7[2]; Wave.sample(T, w.u + 1, w.s, s7); const da = Math.max(.002, Math.abs(s7[2] - a0)); w.u = Math.min(Wave.TIP - 3, w.u + .42 * c * Math.sqrt(Math.max(.08, 1 - .75 * y)) * dt / (da * R.H)); w.s -= R.Vp / R.H * dt || 0;
      Wave.sample(T, w.u, w.s, s7); const wd = .10 + .62 * Math.sqrt(w.t), n = [s7[4], s7[5], s7[6]], lift = .05 + Wave.chop(w.s * R.H + R.peel, s7[2] * R.H - R.flow, U.uChop.value), d = Surf.vec.sub(w.d.slice(), n, Surf.vec.dot(w.d, n)), al = w.k * Math.max(0, 1 - w.t / life) * (nW < 2 ? .6 : 1);
      for (const e of [-1, 1]) { const o = nW * 6 + (e > 0 ? 3 : 0); wp[o] = w.s * R.H + n[0] * lift + d[0] * e * wd; wp[o + 1] = s7[1] * R.H + n[1] * lift + d[1] * e * wd; wp[o + 2] = s7[0] * R.H + n[2] * lift + d[2] * e * wd; wt[o] = e; wt[o + 1] = al; wt[o + 2] = w.l; } nW++;
    }
    wg.setDrawRange(0, Math.max(0, nW - 1) * 6); wg.attributes.position.needsUpdate = wg.attributes.aT.needsUpdate = true;
  }

  /* kamera */
  const want = new V3(), wl = new V3(), tmp = new V3();
  function camera(dt) {
    const H = R.H, p = tmp.set(...R.pos).clone(), wipe = R.state === 'wipe', out = R.state === 'out', m = mode === 'menu' ? [3, 0, 1, 0][menuCam % 4] : out ? 1 : camMode;
    const r = new V3(...(R.state === 'out' ? [1, 0, 0] : R.r)); r.lerp(new V3(...R.d).multiplyScalar(r.length()), .35); r.lerp(tmp.set(r.length(), 0, 0), .15 + .6 * sway.x); if (r.length() > .5) hd.lerp(r.normalize(), 1 - Math.exp(-dt * (R.state === 'air' ? 1.5 : 3.6))).normalize();
    nm.lerp(tmp.set(R.n[0], R.n[1], R.n[2]), 1 - Math.exp(-dt * 3)).normalize(); let fov = 62, roll = 0, k = 9, up = new V3(0, 1, 0);
    if (snapCam) { hd.set(.85, -.1, .3).normalize(); nm.set(...R.n); }
    if (m === 2 && !wipe && !out) {
      want.copy(head).addScaledVector(F, .22).addScaledVector(axis, .24); wl.copy(want).addScaledVector(hd, 6).addScaledVector(F, 4).addScaledVector(N, -2.2); fov = 88; k = 40; up.lerp(N, .45).normalize();
    } else if (m === 0 || wipe) {
      const tb = R.barrel ? 1 : 0; sway.x += (tb - sway.x) * Math.min(1, dt * 2.2); const D = mix(6 + Math.min(H, 60) * .12, 4.6, sway.x), h = mix(1.35 + Math.min(H, 60) * .022, .9, sway.x);
      const side = new V3(nm.x * .4, Math.max(.35, nm.y * .5 + .5), Math.max(0, nm.z) * mix(1.15, .75, sway.x) + .12).normalize();
      want.copy(p).addScaledVector(hd, -D).addScaledVector(side, h * 1.5); wl.copy(p).addScaledVector(hd, 3.6).add(tmp.set(0, mix(1.5 + Math.min(H, 60) * .07, .8, sway.x), mix(-H * .06, 0, sway.x)));
      fov = 62 + 14 * clamp(R.speed / 30, 0, 1) + 10 * sway.x; roll = R.lean * -.07; k = R.state === 'air' ? 5 : 8;
      if (wipe) { want.copy(p).add(tmp.set(-7, 3.5 + H * .05, 9)); wl.copy(p); k = 3; }
    } else {
      const wd = m === 3 ? 1 : 0, a = R.time * .05; want.set(p.x + mix(11 + H * 1.0, 6 + H * 2.6, wd), mix(2.5 + H * .20, H * .34 + 3, wd), Math.max(p.z, .4 * H) + mix(7 + H * 1.0, 9 + H * 1.9, wd) + Math.sin(a) * 3); wl.copy(p).add(tmp.set(-H * mix(.12, .5, wd), H * mix(.10, mode === 'menu' ? -.06 : .16, wd), 0)); fov = mix(50, 46, wd); k = 3.5;
    }
    const e = snapCam ? 1 : 1 - Math.exp(-dt * k); snapCam = false; cp.lerp(want, e); ct.lerp(wl, 1 - Math.exp(-dt * k * 1.3)); if (e === 1) ct.copy(wl);
    // suyun içine girme
    if (!wipe) for (let i = 0; i < 14; i++) { const mg = .55 + U.uChop.value * 2; if (!Wave.inside(T, cp.z / H, (cp.y - mg) / H, cp.x / H) && !Wave.inside(T, (cp.z - .3) / H, cp.y / H, cp.x / H) && !Wave.inside(T, cp.z / H, (cp.y + .35) / H, cp.x / H)) break; cp.lerp(tmp.copy(p).addScaledVector(nm, 1.5).addScaledVector(up, .5), .14); }
    cam.position.copy(cp); const sk = (calm ? .15 : 1) * shake; if (sk > .001) { const t = R.time * 31; cam.position.x += Math.sin(t) * sk * .16; cam.position.y += Math.sin(t * 1.31 + 2) * sk * .16; }
    cam.up.copy(up).applyAxisAngle(tmp.copy(ct).sub(cp).normalize(), roll); cam.lookAt(ct); cam.fov += (fov - cam.fov) * Math.min(1, dt * 4); const as = innerWidth / innerHeight; if (as < 1) cam.fov = Math.max(cam.fov, 0); cam.aspect = as; const f0 = cam.fov; if (as < 1) cam.fov = Math.min(100, 2 * Math.atan(Math.tan(f0 * Math.PI / 360) * mix(1.45, 1, as)) * 180 / Math.PI); cam.updateProjectionMatrix(); cam.fov = f0; cam.updateMatrixWorld();
    man.visible = board.visible = true; U.uCam.value.copy(cam.position);
  }

  /* çizim */
  let rt, bl = [], scale = Q.scale, W0 = 0, H0 = 0; const px = new THREE.Vector2(), res = new THREE.Vector2(), sunS = new THREE.Vector2();
  const mDown = pm(GL.down, { tA: { value: null }, uPx: { value: px }, uFirst: { value: 0 } }), mUp = pm(GL.up, { tA: { value: null }, tB: { value: null }, uPx: { value: px } });
  const fu = { tA: { value: null }, tB: { value: null }, uFt: U.uFt, uSunS: { value: sunS }, uRes: { value: res }, uTime: U.uTime, uWet: { value: 0 }, uUnder: { value: 0 }, uSpeed: { value: 0 }, uRay: { value: 0 }, uExp: { value: 1 }, uFlash: { value: 0 }, uSatu: { value: 1 }, uTint: U.uTint, uScat: U.uScat }, mFinal = pm(GL.final, fu);
  function size() {
    const d = Math.min(devicePixelRatio || 1, Q.maxDpr) * scale, w = Math.max(2, Math.round(innerWidth * d)), h = Math.max(2, Math.round(innerHeight * d)); if (w === W0 && h === H0) return; W0 = w; H0 = h; gl.setSize(w, h, false); res.set(w, h);
    rt && rt.dispose(); bl.forEach(b => b.forEach(x => x.dispose())); rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: Q.msaa }); bl = []; let a = w, b = h; for (let i = 0; i < 5; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); bl.push([new THREE.WebGLRenderTarget(a, b, HF), new THREE.WebGLRenderTarget(a, b, HF)]); }
  }
  function draw() {
    size(); U.uH.value = R.H; U.uPeel.value = R.peel; U.uFlow.value = R.flow; U.uTime.value = tw % 3600; U.uSC.value = clamp(cam.position.x / R.H, -3, 3);
    U.uInvVP.value.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert();
    if (coast) { coast.position.set(cam.position.x - (R.peel * .25) % 700 + 250, 0, cam.position.z * .6); }
    gl.setRenderTarget(rt); gl.clear(); gl.render(scene, cam);
    let src = rt.texture, sw = W0, sh = H0; bl.forEach((b, i) => { mDown.uniforms.tA.value = src; mDown.uniforms.uFirst.value = i ? 0 : 1; px.set(1 / sw, 1 / sh); pass(mDown, b[0]); src = b[0].texture; sw = b[0].width; sh = b[0].height; });
    for (let i = 3; i >= 0; i--) { mUp.uniforms.tA.value = i === 3 ? bl[4][0].texture : bl[i + 1][1].texture; mUp.uniforms.tB.value = bl[i][0].texture; px.set(1 / bl[i + 1][0].width, 1 / bl[i + 1][0].height); pass(mUp, bl[i][1]); }
    const s = tmp.copy(U.uSun.value).multiplyScalar(5000).add(cam.position).project(cam), vis = s.z < 1 && Math.abs(s.x) < 1.5 && Math.abs(s.y) < 1.5; sunS.set(s.x * .5 + .5, s.y * .5 + .5);
    fu.tA.value = rt.texture; fu.tB.value = bl[0][1].texture; fu.uWet.value = wet; fu.uUnder.value = under; fu.uSpeed.value = calm ? 0 : mode === 'play' && R.state === 'ride' ? smooth(14, 44, R.ground) * .55 : 0; fu.uRay.value = vis ? 1 - smooth(1, 1.5, Math.max(Math.abs(s.x), Math.abs(s.y))) : 0; fu.uExp.value = look.exp * (1 + .35 * sway.x); fu.uFlash.value = R.state === 'wipe' ? Math.exp(-Math.max(0, R.afterT - 1) * .55) : 0; fu.uSatu.value = look.sat;
    pass(mFinal, null);
  }

  /* arayüz */
  const nf = n => Math.round(n).toLocaleString('tr-TR'), dec = n => n.toFixed(1).replace('.', ',');
  const txt = (id, v) => { const e = $(id); if (e.textContent !== v) e.textContent = v; };
  function screen(m) { mode = m; document.body.dataset.mode = m; }
  let msgT = 0; function msg(a, b, tone) { $('msg').innerHTML = ''; const x = document.createElement('b'), y = document.createElement('span'); x.textContent = a; y.textContent = b || ''; $('msg').append(x, y); $('msg').className = 'on ' + (tone || ''); msgT = 1.7; }
  function hud(dt) {
    $('hud').classList.toggle('sunk', R.state === 'wipe');
    txt('spd', String(Math.round(R.ground * 3.6))); txt('hgt', dec(R.H)); txt('sco', nf(R.score)); $('bal').style.transform = `scaleX(${R.balance.toFixed(3)})`; $('balw').className = R.balance < .35 ? 'low' : '';
    txt('mul', '×' + R.combo); $('mul').style.opacity = R.combo > 1 ? clamp(R.comboT / 1.5, .25, 1) : 0; $('tube').className = R.barrel && R.barrelT > .4 ? 'on' : ''; if (R.barrel) txt('tubeT', dec(R.barrelT));
    if (msgT > 0 && (msgT -= dt) <= 0) $('msg').className = '';
    // dalga ile aranı gösteren şerit
    $('dot').style.left = clamp(50 + R.sig * 13, 2, 98) + '%';
  }
  const cards = $('spots'); Object.values(SPOTS).forEach(s => { const b = document.createElement('button'); b.type = 'button'; b.id = 'spot-' + s.id; b.innerHTML = `<strong>${s.name}</strong><em>${s.endless ? '12 m → ∞' : s.H + ' m'}</em>`; b.onclick = () => pick(s.id); cards.append(b); });
  function marks() { for (const s of Object.values(SPOTS)) $('spot-' + s.id).setAttribute('aria-pressed', s.id === spot); txt('brief', BRIEF[spot]); const b = best[spot]; txt('best', b ? `En iyi: ${nf(b.score)} puan, tüpte ${dec(b.tube)} sn` : 'Henüz kayıtlı bir sürüşün yok.'); }
  let busy = false; async function pick(id) { if (busy || id === spot) return; busy = true; document.body.classList.add('busy'); await next(); await loadSpot(id); marks(); busy = false; document.body.classList.remove('busy'); }
  function play() { if (busy) return; Sound.start(); Sound.pause(false); paused = false; newRide(); screen('play'); msg('İpi bırak!', mobile ? 'Dibe inince sola sürükle, tırman' : 'Dibe inince ← ile tırman', ''); $('gl').focus({ preventScroll: true }); }
  function menu() { screen('menu'); newRide(); marks(); }
  function over() {
    const s = R.stats, b = best[spot] || { score: 0, tube: 0 }, rec = R.score > b.score; best[spot] = { score: Math.max(b.score, Math.round(R.score)), tube: Math.max(b.tube, s.tube) }; try { localStorage.setItem('devdalga', JSON.stringify(best)); } catch (e) { }
    txt('why', R.why); txt('fin', nf(R.score)); txt('rec', rec ? 'Yeni rekorun' : `Rekorun ${nf(b.score)}`); 
    $('stats').innerHTML = [['En yüksek hız', Math.round(s.top) + ' km/s'], ['En uzun tüp', dec(s.tube) + ' sn'], ['Dalga', dec(s.maxH) + ' m'], ['Yol', nf(s.dist) + ' m'], ['Dudak vuruşu', s.snaps], ['Hava', s.airs]].map(([a, v]) => `<div><dt>${a}</dt><dd>${v}</dd></div>`).join(''); screen('over'); $('again').focus({ preventScroll: true });
  }
  function pause(v) { if (mode !== 'play') return; paused = v == null ? !paused : v; document.body.classList.toggle('paused', paused); Sound.pause(paused); }
  const CAMS = ['Takip', 'Kanal', 'Sörfçünün gözü']; function camNext() { camMode = (camMode + 1) % 3; snapCam = true; if (mode === 'play') msg(CAMS[camMode], 'kamera'); }
  $('go').onclick = play; $('again').onclick = play; $('back').onclick = menu; $('res').onclick = () => pause(false); $('quit').onclick = () => { pause(false); menu(); }; $('pz').onclick = () => pause(); $('cm').onclick = camNext; $('snd').onclick = () => { const on = Sound.toggle(); $('snd').setAttribute('aria-pressed', on); $('snd').textContent = on ? 'Ses açık' : 'Ses kapalı'; };
  const KM = { ArrowLeft: 'l', KeyA: 'l', ArrowRight: 'r', KeyD: 'r', ArrowUp: 't', KeyW: 't', Space: 't', ArrowDown: 's', KeyS: 's', ShiftLeft: 's' };
  addEventListener('keydown', e => { if (KM[e.code]) { keys[KM[e.code]] = true; if (mode === 'play') e.preventDefault(); } if (e.repeat) return; if (e.code === 'KeyC') camNext(); if (e.code === 'KeyM') $('snd').click(); if (e.code === 'KeyP' || e.code === 'Escape') pause(); if (e.code === 'KeyR' && (mode === 'over' || mode === 'play')) play(); if (e.code === 'Enter' && document.activeElement.tagName !== 'BUTTON' && (mode === 'menu' || mode === 'over')) play(); });
  addEventListener('keyup', e => { if (KM[e.code]) keys[KM[e.code]] = false; }); addEventListener('blur', () => { for (const k in keys) keys[k] = false; pause(true); }); document.addEventListener('visibilitychange', () => document.hidden && pause(true));
  let tid = null, tx = 0; const pad = $('gl');
  pad.addEventListener('pointerdown', e => { if (mode !== 'play' || tid !== null) return; tid = e.pointerId; tx = e.clientX; pad.setPointerCapture(tid); });
  pad.addEventListener('pointermove', e => { if (e.pointerId !== tid) return; const d = (e.clientX - tx) / 62; touch.steer = clamp(d, -1, 1); if (Math.abs(d) > 1) tx = e.clientX - Math.sign(d) * 62; }); const rel = e => { if (e.pointerId === tid) { tid = null; touch.steer = 0; } }; pad.addEventListener('pointerup', rel); pad.addEventListener('pointercancel', rel);
  for (const [id, k] of [['bt', 'tuck'], ['bs', 'stall']]) { const b = $(id); b.addEventListener('pointerdown', e => { e.preventDefault(); touch[k] = true; b.setPointerCapture(e.pointerId); }); for (const ev of ['pointerup', 'pointercancel']) b.addEventListener(ev, () => touch[k] = false); b.addEventListener('contextmenu', e => e.preventDefault()); }
  let gpB = 0; function read() {
    let s = (keys.r ? 1 : 0) - (keys.l ? 1 : 0) + touch.steer, t = keys.t || touch.tuck, b = keys.s || touch.stall; const g = navigator.getGamepads && [...navigator.getGamepads()].find(x => x && x.connected);
    if (g) { const a = g.axes[0] || 0; if (Math.abs(a) > .12) s += a; t = t || g.buttons[0]?.pressed || g.buttons[7]?.pressed; b = b || g.buttons[1]?.pressed || g.buttons[6]?.pressed; const st = g.buttons[9]?.pressed; if (st && !gpB) mode === 'play' ? pause() : play(); gpB = st; }
    inp.steer = clamp(s, -1, 1); inp.tuck = !!t; inp.stall = !!b;
  }

  /* döngü */
  let acc = 0; function tick(dt) {
    read(); if (mode === 'play' && paused) return;
    const target = R.state === 'wipe' && R.afterT < 1.1 ? .32 : R.state === 'air' ? .62 : R.barrel && R.barrelT < 1.6 ? .7 : 1; slow += (target - slow) * Math.min(1, dt * 5); const d = dt * slow; tw += d; acc += d;
    if (mode === 'menu') { bot(R, inp); if (R.state === 'out' || R.state === 'wipe' || R.time > 70) newRide(); menuT += dt; if (menuT > 9) { menuT = 0; menuCam++; snapCam = true; } }
    let n = 0; while (acc > 1 / 120 && n++ < 12) { R.step(1 / 120, DEV.input || inp); acc -= 1 / 120; } if (n >= 12) acc = 0;
    for (const e of R.events) if (mode === 'play') {
      if (e.type === 'trick') { msg(e.name, '+' + nf(e.pts), 'pts'); Sound.tone(e.combo); } else if (e.type === 'section') { msg('Bölüm kapanıyor', 'Çömel ve hızlan', 'bad'); Sound.hit(120, 1.1, 1.6); } else if (e.type === 'tubeIn') msg('Tüptesin', 'Hattını koru', ''); else if (e.type === 'tubeOut') { wet = Math.min(1, wet + .7); }
      else if (e.type === 'snap') { burst(90, 1.3); Sound.hit(1800, .5, .5, 'w'); } else if (e.type === 'land') { burst(clamp(e.hit * 160, 20, 160), 1); Sound.hit(180, clamp(e.hit * 1.6, .2, 1.6), .5); shake = Math.min(1.5, shake + e.hit * 1.4); }
      else if (e.type === 'wipe') { burst(260, 1.7); Sound.hit(90, 2.2, 2.2); shake = 1.8; wet = 1; msg(e.why, '', 'bad'); } else if (e.type === 'out') msg(e.why, '+' + nf(e.bonus), 'pts');
    }
    R.events.length = 0;
    const near = clamp(1.15 - Math.abs(R.sig + 1) * .28, .15, 1), ts = Math.sqrt(R.H / 12);
    shake += ((mode === 'play' && R.state === 'ride' ? clamp((R.shake || 0) * .7 + .10 * near * near + clamp(R.speed / 60, 0, .3) * .3, 0, 1) : .02) - shake) * Math.min(1, dt * 3.5);
    const wg0 = R.barrel ? .06 : spitT > 0 && R.sig < 1.2 && R.sig > -2 ? .5 : 0; wet += (wg0 - wet) * dt * (wg0 > wet ? .7 : .33);
    emit(d); stepParts(d, -(R.Vp || 10), -.55 * Math.sqrt(9.81 * R.H)); placeSurfer(d); camera(dt);
    if (mode === 'play') {
      hud(dt); under = R.state === 'wipe' ? smooth(.9, 1.35, R.afterT) : 0; if (R.state === 'wipe' && R.afterT > 3.6 || R.state === 'out' && R.afterT > 2.6) over();
    } else if (mode === 'over') under = R.state === 'wipe' ? 1 : 0; else under = 0;
    Sound.update({ H: R.H, near: mode === 'play' ? near : .35, speed: mode === 'play' ? clamp(R.ground / 36, 0, 1) : .1, ride: mode === 'play' && R.state === 'ride' ? 1 : 0, carve: clamp(Math.abs(R.turn) * .5, 0, 1), tube: mode === 'play' && R.barrel ? 1 : 0, under });
  }
  let last = 0, slowF = 0, fastF = 0; function loop(t) {
    requestAnimationFrame(loop); const raw = (t - last) / 1000; last = t; if (raw > .5) return; const dt = Math.min(raw, .05);
    // kare hızına göre çözünürlüğü ayarla
    if (raw > .0245) { slowF++; fastF = 0; } else { fastF++; slowF = Math.max(0, slowF - .5); } if (slowF > 26 && scale > .45) { scale = Math.max(.45, scale * .86); slowF = 0; } else if (fastF > 500 && scale < Q.scale) { scale = Math.min(Q.scale, scale * 1.1); fastF = 0; }
    tick(dt); if (!busy) draw();
  }
  async function boot() {
    const bar = p => $('bar').style.transform = `scaleX(${p})`; await next(); U.uNt.value = bakeTex(GL.waves, 1024); bar(.12); await next(); U.uFt.value = bakeTex(GL.foam, 1024); bar(.2); await next();
    man = obj(Body.surfer(Q.body), 0, { uB: { value: B1 } }); board = obj(Body.board(), 1); ski = obj(Body.ski(.04), 2, { uShade: { value: 1 } }); skiMan = obj(man.geometry, 0, { uB: { value: B2 }, uShade: { value: 1 } }); bar(.34); await next();
    await loadSpot(DEV.spot || spot, p => bar(.34 + p * .6)); marks(); screen('menu'); tick(1 / 60); draw(); bar(1); document.body.classList.add('ready');
    Object.defineProperties(DEV, { R: { get: () => R }, mode: { get: () => mode } }); Object.assign(DEV, { tick, draw, play, over, menu, pick, setCam: c => { camMode = c; snapCam = true; }, setMenuCam: c => { menuCam = c; menuT = 0; snapCam = true; }, cam, gl }); window.DEV = DEV; if (!DEV.manual) requestAnimationFrame(loop);
  }
  boot().catch(e => { console.error(e); $('loadt').textContent = 'Oyun açılamadı: ' + e.message; });
})();
