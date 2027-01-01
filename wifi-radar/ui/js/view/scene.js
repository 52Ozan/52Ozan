// Camera, atmosphere and picture finish. Draws whatever the engine reports.

import * as THREE from '../../vendor/three.js';
import { OrbitControls, EffectComposer, RenderPass, UnrealBloomPass, ShaderPass, OutputPass } from '../../vendor/three.js';
import { House, baseOf, WALL } from './house.js';
import { Figure } from './figure.js';

const FINISH = {
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uGrain: { value: 0.035 }, uVignette: { value: 0.62 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime, uGrain, uVignette; varying vec2 vUv;
    float n(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uTime) * 43758.5453); }
    void main() {
      vec2 c = vUv - 0.5; float r = dot(c, c);
      vec3 col = vec3(texture2D(tDiffuse, vUv + c * r * 0.006).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv - c * r * 0.006).b);
      col *= 1.0 - uVignette * smoothstep(0.12, 0.62, r);
      gl_FragColor = vec4(col + (n(vUv * 913.0) - 0.5) * uGrain, 1.0);
    }`,
};

export class View {
  /** @param free tells the top and bottom of the area between the panels, or null where they lie beside the home */
  constructor(canvas, labels, free) {
    this.free = free; this.canvas = canvas; this.labels = labels; this.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping; this.renderer.toneMappingExposure = 1.05;
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color('#070a11');
    this.camera = new THREE.PerspectiveCamera(42, 1, 0.1, 200);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.07, maxPolarAngle: 1.45, minDistance: 3, maxDistance: 60, autoRotate: !this.calm, autoRotateSpeed: 0.35 });
    this.controls.addEventListener('start', () => { this.touched = performance.now(); });
    this.composer = new EffectComposer(this.renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.38, 0.5, 0.22); this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass()); this.finish = new ShaderPass(FINISH); this.composer.addPass(this.finish);
    this.figures = new Map(); this.tags = new Map(); this.ghosts = [];
    this.#space(); this.ratio = Math.min(devicePixelRatio || 1, 2); this.slow = 0;
    this.sizer = new ResizeObserver(() => this.resize()); this.sizer.observe(canvas.parentElement); this.resize();
  }

  #space() {
    const count = 420, pos = new Float32Array(count * 3), size = new Float32Array(count);
    let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < count; i++) { const a = rnd() * 6.283, r = 9 + rnd() * 26; pos.set([Math.cos(a) * r, rnd() * 15 - 1, Math.sin(a) * r], i * 3); size[i] = 0.5 + rnd() * 1.6; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    this.dust = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'attribute float aSize; uniform float uTime; varying float vA; void main(){ vec3 p = position; p.y += sin(uTime * 0.12 + position.x) * 0.5; vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = clamp(aSize * 44.0 / -mv.z, 1.0, 7.0); vA = 0.35 + 0.25 * sin(uTime * 0.5 + position.z); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'varying float vA; void main(){ float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(vec3(0.20, 0.27, 0.36) * vA * smoothstep(0.5, 0.1, d), 1.0); }',
    }));
    this.centre = new THREE.Group(); this.centre.add(this.dust); this.scene.add(this.centre);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(90, 90), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec2 vP; void main(){ float r = length(vP), d = length(fract(vP) - 0.5), w = fwidth(vP.x) + fwidth(vP.y);
        float dots = (1.0 - smoothstep(0.014, 0.014 + w, d)) * min(1.0, 0.05 / w);
        gl_FragColor = vec4(vec3(0.014, 0.024, 0.040) * exp(-r * 0.10) + vec3(0.09, 0.20, 0.25) * dots * exp(-r * 0.11), 1.0); }`,
    }));
    ground.rotation.x = -Math.PI / 2; ground.position.y = -0.06; ground.renderOrder = -3; this.centre.add(ground);
  }

  setHome(home, plan) {
    if (this.house) { this.scene.remove(this.house.group); this.house.dispose(); }
    for (const f of this.figures.values()) { this.scene.remove(f.group); f.dispose(); } this.figures.clear();
    for (const t of this.tags.values()) t.node.remove(); this.tags.clear();
    this.house = new House(home, plan); this.scene.add(this.house.group); this.home = home;
    for (const r of home.rooms) this.#tag(`room:${r.id}`, 'room', r.name, new THREE.Vector3(r.x + r.w / 2, baseOf(r.floor) + 0.02, r.y + r.d / 2));
    for (const d of home.devices || []) if (Number.isFinite(d.x)) this.#tag(`dev:${d.id}`, 'device', d.name, new THREE.Vector3(d.x, baseOf(d.floor) + (d.z ?? 0.8) + (d.kind === 'tv' ? 1.05 : 0.62), d.y));
    if (home.router && Number.isFinite(home.router.x)) this.#tag('dev:router', 'device router', 'Router', new THREE.Vector3(home.router.x, baseOf(home.router.floor) + (home.router.z ?? 1) + 0.62, home.router.y));
    this.frameHome();
  }

  #tag(id, kind, text, at) {
    let t = this.tags.get(id);
    if (!t) {
      const node = document.createElement('div'); node.className = `tag ${kind}`; const name = document.createElement('b'), more = document.createElement('i'); node.append(name, more); this.labels.append(node);
      this.tags.set(id, t = { node, name, more, at: new THREE.Vector3() });
    }
    if (t.text !== text) { t.name.textContent = text; t.text = text; }
    if (at) t.at.copy(at);
    return t;
  }

  /** Puts the whole home in view. */
  frameHome(top = false) {
    const rooms = this.home?.rooms || []; if (!rooms.length) { this.controls.target.set(0, 0, 0); this.camera.position.set(8, 8, 10); return; }
    const x0 = Math.min(...rooms.map((r) => r.x)), x1 = Math.max(...rooms.map((r) => r.x + r.w)), y0 = Math.min(...rooms.map((r) => r.y)), y1 = Math.max(...rooms.map((r) => r.y + r.d));
    const floors = Math.max(...rooms.map((r) => r.floor || 0)), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, high = baseOf(floors) + WALL;
    this.centre.position.set(cx, 0, cy); this.controls.target.set(cx, high * 0.3, cy); this.top = top;
    const dir = (top ? new THREE.Vector3(0.001, 1, 0.02) : new THREE.Vector3(0.62, 0.78, 0.92)).normalize();
    // Step back until every corner fits in the free area between the panels.
    const gap = this.#aim(), side = this.w > 1020 ? 1 - 560 / this.w : this.w > 720 ? 0.66 : 0.96, up = gap ? gap.up : this.h > this.w ? 0.5 : 0.74, mid = gap?.mid || 0, p = new THREE.Vector3();
    this.touched = false;
    const corners = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => new THREE.Vector3(i & 1 ? x1 : x0, i & 2 ? high : 0, i & 4 ? y1 : y0));
    for (let far = 4; far < 80; far *= 1.04) {
      this.camera.position.copy(this.controls.target).addScaledVector(dir, far); this.camera.lookAt(this.controls.target); this.camera.updateMatrixWorld();
      if (corners.every((c) => { p.copy(c).project(this.camera); return p.z < 1 && Math.abs(p.x) < side && Math.abs(p.y - mid) < up; })) break;
    }
    this.controls.autoRotate = !top && !this.calm && this.orbit !== false; this.controls.update();
  }
  /** On a phone the panels lie above and below the home: moves the picture to the middle of what is left. */
  #aim() {
    const gap = this.free?.(); if (!gap || gap[1] - gap[0] < 120) { if (this.camera.view) this.camera.clearViewOffset(); this.room = 0; return null; }
    const [top, bottom] = gap, at = (top + bottom) / 2; this.room = bottom - top;
    this.camera.setViewOffset(this.w, this.h, 0, this.h / 2 - at, this.w, this.h);
    return { mid: 1 - 2 * at / this.h, up: this.room / this.h * 0.94 };
  }
  /** The panels changed size. Keeps the person's own view if they turned it. */
  refit() { const was = this.room; this.#aim(); if (!this.touched && this.home && Math.abs(this.room - was) > 24) this.frameHome(this.top); }
  setOrbit(on) { this.orbit = on; this.controls.autoRotate = on; }

  show(frame) {
    this.frame = frame; this.house?.show(frame); const seen = new Set();
    for (const k of frame.vague ? [] : frame.tracks) {
      seen.add(k.id); let f = this.figures.get(k.id);
      if (!f) { f = new Figure(); this.figures.set(k.id, f); this.scene.add(f.group); }
      f.set({ x: k.x, y: k.y, height: baseOf(k.floor), radius: Math.max(0.55, Math.min(5, k.radius)), active: k.active, level: k.level, age: (frame.t - k.lastSeen) / 1000 });
      const room = this.home.rooms.find((r) => r.id === k.room)?.name || '', t = this.#tag(`who:${k.id}`, 'who', k.active ? room : 'Last seen here');
      t.node.classList.toggle('resting', !k.active);
      t.more.textContent = k.active ? `${Math.round(k.certainty * 100)}% sure` : ago((frame.t - k.lastSeen) / 1000); t.figure = f;
    }
    for (const [id, f] of this.figures) if (!seen.has(id)) { this.scene.remove(f.group); f.dispose(); this.figures.delete(id); const t = this.tags.get(`who:${id}`); t?.node.remove(); this.tags.delete(`who:${id}`); }
    for (const r of this.home.rooms) this.tags.get(`room:${r.id}`)?.node.classList.toggle('named', frame.tracks.some((k) => k.active && k.room === r.id));
    for (const p of frame.paths) { const t = this.tags.get(`dev:${p.id}`); if (t) { t.more.textContent = p.fresh ? `${Math.round(p.rssi)} dBm` : 'silent'; t.node.classList.toggle('hot', p.activity > 0.4); } }
  }

  /** Demo only: where the pretend people really are. */
  showTruth(list) {
    while (this.ghosts.length < list.length) {
      const g = new THREE.Group(), m = new THREE.LineBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.8 });
      const ring = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(Array.from({ length: 40 }, (_, i) => new THREE.Vector3(Math.cos(i / 40 * 6.283) * 0.24, 0.05, Math.sin(i / 40 * 6.283) * 0.24))), m);
      g.add(ring, new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0.05, 0), new THREE.Vector3(0, 1.9, 0)]), m)); this.scene.add(g); this.ghosts.push(g);
    }
    this.ghosts.forEach((g, i) => { const p = list[i]; g.visible = !!p; if (p) { g.position.set(p.x, baseOf(p.floor), p.y); g.scale.set(1, p.size ?? 1, 1); } });
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas.parentElement; if (!w || !h) return;
    this.renderer.setPixelRatio(this.ratio); this.renderer.setSize(w, h, false); this.composer.setPixelRatio(this.ratio); this.composer.setSize(w, h);
    const was = this.camera.aspect; this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.w = w; this.h = h;
    if (this.home && Math.abs(was - this.camera.aspect) > 0.15) this.frameHome(this.top); else this.#aim();
  }

  start() {
    let last = performance.now();
    const loop = (now) => { this.running = requestAnimationFrame(loop); const dt = Math.min(0.1, (now - last) / 1000); last = now; if (!document.hidden) this.draw(dt, now / 1000); };
    this.running = requestAnimationFrame(loop);
  }

  draw(dt, time) {
    // Drop sharpness before dropping frames.
    this.slow = this.slow * 0.96 + (dt > 0.034 ? 0.04 : 0); if (this.slow > 0.7 && this.ratio > 0.8 && !this.fixed) { this.ratio = Math.max(0.75, this.ratio * 0.75); this.slow = 0; this.resize(); }
    this.controls.update(dt); this.dust.material.uniforms.uTime.value = time; this.house?.update(dt, time);
    for (const f of this.figures.values()) f.update(dt, time);
    this.finish.uniforms.uTime.value = time % 10; this.composer.render(dt); this.#placeTags();
  }

  /** Puts every label over its object. Where two would overlap, the less important one moves aside, or hides. */
  #placeTags() {
    const p = new THREE.Vector3(), taken = [], rank = (id) => (id.startsWith('who:') ? 0 : id.startsWith('room:') ? 1 : id === 'dev:router' ? 2 : 3);
    for (const [id, t] of [...this.tags].sort((a, b) => rank(a[0]) - rank(b[0]))) {
      const kind = rank(id);
      if (kind === 0) p.copy(t.figure.pos).setY(t.figure.pos.y + 2.25); else p.copy(t.at);
      p.project(this.camera); const off = p.z > 1 || Math.abs(p.x) > 1.1 || Math.abs(p.y) > 1.1, hidden = kind === 1 && t.node.classList.contains('named');
      if (off) { t.node.style.display = 'none'; continue; }
      const x = (p.x + 1) / 2 * this.w, y = (1 - p.y) / 2 * this.h, text = t.more.textContent;
      const w = Math.max(t.name.textContent.length * [8.2, 7.6, 6.4, 6.4][kind], text.length * 6.8) / 2 + 3, h = ([19, 18, 15, 15][kind] + (text ? 14 : 0)) / 2 + 1;
      const free = (dy) => taken.every((o) => Math.abs(o.x - x) > o.w + w || Math.abs(o.y - y - dy) > o.h + h);
      // The place used last comes first, so that labels do not jump about.
      const dy = kind === 0 || hidden ? 0 : [t.dy ?? 0, 0, -16, 16, -32, 32].find(free);
      t.node.style.display = ''; t.node.classList.toggle('covered', dy === undefined);
      if (dy !== undefined) { t.dy = dy; if (!hidden) taken.push({ x, y: y + dy, w, h }); }
      t.node.style.transform = `translate(-50%, -50%) translate(${x.toFixed(1)}px, ${(y + (dy ?? 0)).toFixed(1)}px)`;
    }
  }
}

export const ago = (s) => (s < 60 ? `${Math.max(0, Math.round(s))} s ago` : `${Math.round(s / 60)} min ago`);
