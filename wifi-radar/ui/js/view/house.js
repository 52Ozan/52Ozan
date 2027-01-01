// See-through rooms, floor cells, router with its waves, and the devices.

import * as THREE from '../../vendor/three.js';
import { sharedWall } from '../engine/plan.js';

export const WALL = 2.3;            // drawn wall height, lower than real so you can look in
export const STOREY = 3.4;          // drawn distance between floors
const DOOR = 0.9, DOOR_TOP = 2.0;
const GREEN = new THREE.Color('#00d878'), LINE = new THREE.Color('#2f8f86'), BLUE = new THREE.Color('#3a6bff'), AMBER = new THREE.Color('#ffb020');

const glow = (color, opacity) => new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending });
const lines = (points, material) => new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points), material);
const v = (x, h, y) => new THREE.Vector3(x, h, y);
export const baseOf = (floor) => (floor || 0) * STOREY;

/** Splits each side of a room into solid wall pieces around its doors. */
function sides(room, doors) {
  const { x, y, w, d, floor } = room;
  return [
    { axis: 'x', at: y, from: x, to: x + w }, { axis: 'x', at: y + d, from: x, to: x + w },
    { axis: 'y', at: x, from: y, to: y + d }, { axis: 'y', at: x + w, from: y, to: y + d },
  ].map((s) => {
    const gaps = doors.filter((o) => o.floor === floor && o.axis === s.axis && Math.abs((s.axis === 'x' ? o.y : o.x) - s.at) < 0.3)
      .map((o) => (s.axis === 'x' ? o.x : o.y)).filter((c) => c > s.from && c < s.to).sort((a, b) => a - b);
    const solid = []; let at = s.from;
    for (const c of gaps) { if (c - DOOR / 2 > at) solid.push([at, c - DOOR / 2]); at = c + DOOR / 2; }
    if (s.to > at) solid.push([at, s.to]);
    return { ...s, gaps, solid };
  });
}

function wallMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uGlow: { value: 0 }, uColor: { value: new THREE.Color('#1c6f7c') }, uHot: { value: GREEN } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform float uGlow; uniform vec3 uColor; uniform vec3 uHot; varying vec2 vUv;
      void main() { float low = pow(1.0 - vUv.y, 1.8); vec3 c = mix(uColor, uHot, uGlow * 0.9);
        gl_FragColor = vec4(c * (0.03 + low * (0.11 + 0.03 * uGlow)), 1.0); }`,
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  });
}

const box = (w, h, d, y = h / 2) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(0, y, 0); return g; };
const SHAPES = {
  tv: () => [box(0.95, 0.55, 0.05, 0.42), box(0.34, 0.03, 0.2, 0.02), box(0.05, 0.14, 0.04, 0.08)],
  computer: () => { const lid = box(0.36, 0.24, 0.014, 0.12); lid.rotateX(-0.28); lid.translate(0, 0.02, -0.12); return [box(0.36, 0.02, 0.25, 0.01), lid]; },
  printer: () => [box(0.44, 0.17, 0.36, 0.1), box(0.3, 0.03, 0.24, 0.21), box(0.28, 0.015, 0.16, 0.02).translate(0, 0, 0.24)],
  speaker: () => [new THREE.CylinderGeometry(0.075, 0.085, 0.24, 20).translate(0, 0.12, 0)],
  light: () => [new THREE.ConeGeometry(0.14, 0.17, 20, 1, true).translate(0, 0.36, 0), new THREE.CylinderGeometry(0.012, 0.012, 0.3, 8).translate(0, 0.15, 0), new THREE.CylinderGeometry(0.08, 0.08, 0.015, 16)],
  console: () => [box(0.3, 0.07, 0.26, 0.035)],
  phone: () => [box(0.075, 0.15, 0.01, 0.08)],
  plug: () => [box(0.12, 0.12, 0.12, 0.06)],
  other: () => [box(0.2, 0.1, 0.2, 0.05)],
};

export class House {
  constructor(home, plan) {
    this.home = home; this.plan = plan; this.group = new THREE.Group(); this.disposables = [];
    this.rooms = home.rooms.map((r) => this.#room(r));
    this.#cells();
    if (home.router && Number.isFinite(home.router.x)) this.#router(home.router);
    this.devices = new Map(); this.links = new Map();
    for (const d of home.devices || []) if (Number.isFinite(d.x)) this.#device(d);
  }

  #room(room) {
    const base = baseOf(room.floor), g = new THREE.Group(); this.group.add(g);
    const slab = new THREE.Mesh(new THREE.PlaneGeometry(room.w, room.d), new THREE.MeshBasicMaterial({ color: '#070f16', transparent: true, opacity: room.floor ? 0.55 : 0.92, depthWrite: false }));
    slab.rotation.x = -Math.PI / 2; slab.position.set(room.x + room.w / 2, base - 0.02, room.y + room.d / 2); slab.renderOrder = -2; g.add(slab);
    const material = wallMaterial(), edges = [], faint = [];
    for (const s of sides(room, this.plan.doors)) {
      const p = (along, h) => (s.axis === 'x' ? v(along, base + h, s.at) : v(s.at, base + h, along));
      for (const [a, b] of s.solid) {
        const wall = new THREE.Mesh(new THREE.PlaneGeometry(b - a, WALL), material); wall.position.copy(p((a + b) / 2, WALL / 2));
        if (s.axis === 'y') wall.rotation.y = Math.PI / 2;
        g.add(wall); edges.push(p(a, 0), p(b, 0)); faint.push(p(a, WALL), p(b, WALL));
      }
      for (const c of s.gaps) {
        const l = c - DOOR / 2, r = c + DOOR / 2;
        faint.push(p(l, 0), p(l, DOOR_TOP), p(r, 0), p(r, DOOR_TOP), p(l, DOOR_TOP), p(r, DOOR_TOP), p(l, WALL), p(r, WALL));
      }
    }
    for (const [x, y] of [[0, 0], [1, 0], [0, 1], [1, 1]]) faint.push(v(room.x + x * room.w, base, room.y + y * room.d), v(room.x + x * room.w, base + WALL, room.y + y * room.d));
    const edge = glow(LINE.clone(), 0.75), top = glow(LINE.clone(), 0.3);
    g.add(lines(edges, edge), lines(faint, top));
    return { id: room.id, material, edge, top, glow: 0, want: 0 };
  }

  #cells() {
    const { plan } = this, size = plan.cellSize * 0.66;
    this.cells = new THREE.InstancedMesh(new THREE.BoxGeometry(size, 1, size * 0.72).translate(0, 0.5, 0), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.95, depthWrite: false, blending: THREE.AdditiveBlending }), Math.max(1, plan.size));
    this.cells.count = plan.size; this.cells.frustumCulled = false;
    this.cellNow = new Float32Array(plan.size); this.cellWant = new Float32Array(plan.size);
    this.group.add(this.cells); this.#paintCells(1);
  }

  #paintCells(ease) {
    const { plan, cells } = this, m = new THREE.Matrix4(), c = new THREE.Color();
    const low = new THREE.Color('#0d5a39'), mid = new THREE.Color('#19c86b'), high = new THREE.Color('#8dff5a');
    for (let i = 0; i < plan.size; i++) {
      const k = this.cellNow[i] += (this.cellWant[i] - this.cellNow[i]) * ease;
      m.makeScale(1, 0.012 + 0.07 * k * k, 1).setPosition(plan.x[i], baseOf(plan.floor[i]), plan.y[i]);
      cells.setMatrixAt(i, m);
      if (k < 0.55) c.copy(low).lerp(mid, k / 0.55); else c.copy(mid).lerp(high, (k - 0.55) / 0.45);
      cells.setColorAt(i, c.multiplyScalar(0.3 + 0.35 * k));
    }
    cells.instanceMatrix.needsUpdate = true; if (cells.instanceColor) cells.instanceColor.needsUpdate = true;
  }

  #router(r) {
    const at = v(r.x, baseOf(r.floor) + (r.z ?? 1), r.y), g = new THREE.Group(); g.position.copy(at); this.group.add(g); this.routerAt = at;
    const skin = new THREE.MeshBasicMaterial({ color: '#0d1830' }), edge = glow(new THREE.Color('#6f9bff'), 0.9);
    const parts = [box(0.34, 0.05, 0.22)];
    for (const x of [-0.14, -0.05, 0.05, 0.14]) { const a = new THREE.CylinderGeometry(0.008, 0.011, 0.24, 8).translate(0, 0.12, 0); a.rotateZ(-x * 1.6).translate(x, 0.05, -0.1); parts.push(a); }
    for (const p of parts) g.add(new THREE.Mesh(p, skin), new THREE.LineSegments(new THREE.EdgesGeometry(p, 30), edge));
    const led = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.012, 0.01), new THREE.MeshBasicMaterial({ color: '#8fb4ff' })); led.position.set(0, 0.028, 0.113); g.add(led); this.led = led;
    g.add(lines([v(0, 0, 0), v(0, baseOf(r.floor) - at.y, 0)], glow(BLUE, 0.35)));
    const wire = new THREE.WireframeGeometry(new THREE.SphereGeometry(1, 34, 22));
    this.waves = [0, 1, 2, 3].map((i) => { const s = new THREE.LineSegments(wire, glow(BLUE.clone(), 0)); s.userData.offset = i / 4; s.frustumCulled = false; g.add(s); return s; });
    const xs = this.home.rooms.flatMap((o) => [o.x, o.x + o.w]), ys = this.home.rooms.flatMap((o) => [o.y, o.y + o.d]);
    this.reach = xs.length ? 0.62 * Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) : 5;
    this.strength = 1;
  }

  #device(d) {
    const g = new THREE.Group(), at = v(d.x, baseOf(d.floor) + (d.z ?? 0.8), d.y); g.position.copy(at); this.group.add(g);
    const edge = glow(new THREE.Color('#7fe9ff'), 0.85);
    for (const p of (SHAPES[d.kind] || SHAPES.other)()) g.add(new THREE.Mesh(p, new THREE.MeshBasicMaterial({ color: '#0a1a24' })), new THREE.LineSegments(new THREE.EdgesGeometry(p, 25), edge));
    if (this.home.rooms.length) { const cx = this.home.router?.x ?? 0, cy = this.home.router?.y ?? 0; g.rotation.y = Math.atan2(cx - d.x, cy - d.y); }
    g.add(lines([v(0, 0, 0), v(0, baseOf(d.floor) - at.y, 0)], glow(new THREE.Color('#2aa7b8'), 0.3)));
    this.devices.set(d.id, { at, edge });
    if (!this.routerAt) return;
    const from = this.routerAt.clone().add(v(0, 0.06, 0)), to = at.clone().add(v(0, 0.08, 0)), len = from.distanceTo(to);
    const material = new THREE.ShaderMaterial({
      uniforms: { uHeat: { value: 0 }, uTime: { value: 0 }, uLen: { value: len }, uOn: { value: 1 }, uCool: { value: BLUE }, uHot: { value: AMBER } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float uHeat, uTime, uLen, uOn; uniform vec3 uCool, uHot; varying vec2 vUv;
        void main() { float d = vUv.y * uLen; float pulse = smoothstep(0.82, 1.0, fract(d * 0.55 - uTime * (0.7 + uHeat)));
          vec3 c = mix(uCool, uHot, smoothstep(0.1, 0.7, uHeat));
          gl_FragColor = vec4(c * (0.14 + 0.36 * uHeat + pulse * (0.35 + 0.6 * uHeat)) * uOn, 1.0); }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    });
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, len, 6, 1, true), material);
    tube.position.copy(from).lerp(to, 0.5); tube.quaternion.setFromUnitVectors(v(0, 1, 0), to.clone().sub(from).normalize());
    this.group.add(tube); this.links.set(d.id, { tube, material, heat: 0, want: 0 });
  }

  show(frame) {
    if (frame.vague) frame = { ...frame, cells: new Float32Array(frame.cells.length), rooms: {} };
    let top = 0; for (const c of frame.cells) if (c > top) top = c;
    for (let i = 0; i < this.cellWant.length; i++) this.cellWant[i] = top > 0 ? Math.min(1, (frame.cells[i] / Math.max(top, 0.02)) ** 0.6) : 0;
    for (const r of this.rooms) r.want = Math.min(1, frame.rooms[r.id] || 0);
    for (const p of frame.paths) { const l = this.links.get(p.id); if (l) { l.want = p.activity; l.on = p.fresh ? 1 : 0.15; } }
    this.live = frame.state !== 'nodata';
  }

  update(dt, time) {
    const ease = 1 - Math.exp(-dt * 3.5);
    this.#paintCells(ease);
    for (const r of this.rooms) {
      r.glow += (r.want - r.glow) * ease; r.material.uniforms.uGlow.value = r.glow;
      r.edge.color.copy(LINE).lerp(GREEN, r.glow); r.edge.opacity = 0.7 + 0.2 * r.glow; r.top.color.copy(r.edge.color); r.top.opacity = 0.28 + 0.4 * r.glow;
    }
    for (const l of this.links.values()) {
      l.heat += (l.want - l.heat) * ease; const u = l.material.uniforms; u.uHeat.value = l.heat; u.uTime.value = time; u.uOn.value = l.on ?? 1;
      const thick = 0.008 + 0.016 * l.heat; l.tube.scale.set(thick, 1, thick);
    }
    if (this.waves) {
      this.strength += ((this.live === false ? 0 : 1) - this.strength) * ease;
      for (const w of this.waves) {
        const k = (time * 0.11 + w.userData.offset) % 1, r = 0.25 + k * this.reach;
        w.scale.setScalar(r); w.rotation.y = time * 0.05 + w.userData.offset * 3; w.material.opacity = 0.13 * Math.sin(Math.PI * Math.min(1, k * 1.05)) ** 0.8 * (1 - k * 0.65) * this.strength;
      }
      this.led.material.color.set('#8fb4ff').multiplyScalar(0.5 + 0.5 * Math.sin(time * 5) ** 2 * this.strength);
    }
  }

  dispose() { this.group.traverse((o) => { o.geometry?.dispose(); if (o.material) o.material.dispose(); }); }
}

export { sharedWall };
