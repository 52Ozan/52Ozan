// The glowing walker. Only its position and the amount of movement are
// measured. The body and its walk are drawn.

import * as THREE from '../../vendor/three.js';

const BODY = new THREE.Color('#1fe07f'), CORE = new THREE.Color('#7ff6ff'), REST = new THREE.Color('#1d4a5c');

const vertex = /* glsl */`
  varying vec3 vN; varying vec3 vV; varying float vY;
  void main() {
    vec4 w = modelMatrix * vec4(position, 1.0); vY = w.y;
    vec4 mv = viewMatrix * w; vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
    gl_Position = projectionMatrix * mv;
  }`;
const fragment = /* glsl */`
  uniform vec3 uEdge; uniform vec3 uCore; uniform float uOpacity; uniform float uTime;
  varying vec3 vN; varying vec3 vV; varying float vY;
  void main() {
    float facing = abs(dot(normalize(vN), normalize(vV)));
    float rim = pow(1.0 - facing, 1.7);
    float scan = 0.9 + 0.1 * sin(vY * 70.0 - uTime * 5.0);
    vec3 c = uCore * (0.05 + 0.10 * facing) + uEdge * (0.10 + 1.15 * rim);
    gl_FragColor = vec4(c * scan, uOpacity * (0.82 + 0.18 * rim));
  }`;

const capsule = (r, len) => new THREE.CapsuleGeometry(r, len, 6, 14);

export class Figure {
  constructor() {
    this.group = new THREE.Group();
    this.material = new THREE.ShaderMaterial({
      uniforms: { uEdge: { value: BODY.clone() }, uCore: { value: CORE.clone() }, uOpacity: { value: 0 }, uTime: { value: 0 } },
      vertexShader: vertex, fragmentShader: fragment, transparent: true, depthWrite: true,
    });
    this.boneMaterial = new THREE.LineBasicMaterial({ color: CORE, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false });
    this.jointMaterial = new THREE.MeshBasicMaterial({ color: '#ff4a5f', transparent: true, opacity: 0, depthWrite: false, depthTest: false });
    this.joint = new THREE.SphereGeometry(0.021, 10, 8);
    this.#build();
    this.#ring();
    this.body.scale.setScalar(1.15);
    this.body.traverse((o) => { o.renderOrder = o.material === this.material ? 10 : o.material === this.boneMaterial ? 11 : 12; });
    this.pos = new THREE.Vector3(); this.aim = new THREE.Vector3(); this.placed = false;
    this.heading = 0; this.phase = 0; this.pace = 0; this.shown = 0; this.radius = 1; this.rest = 0; this.level = 0;
  }

  #limb(parent, y, x, radius, length) {
    const pivot = new THREE.Group(); pivot.position.set(x, y, 0); parent.add(pivot);
    const mesh = new THREE.Mesh(capsule(radius, length - radius), this.material); mesh.position.y = -length / 2; pivot.add(mesh);
    pivot.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, -length, 0)]), this.boneMaterial));
    pivot.add(new THREE.Mesh(this.joint, this.jointMaterial));
    return pivot;
  }

  #build() {
    this.body = new THREE.Group(); this.group.add(this.body);
    this.hips = new THREE.Group(); this.hips.position.y = 0.93; this.body.add(this.hips);
    this.chest = new THREE.Group(); this.hips.add(this.chest);
    const torso = new THREE.Mesh(new THREE.LatheGeometry([[0.001, -0.05], [0.13, -0.03], [0.145, 0.05], [0.125, 0.18], [0.155, 0.34], [0.165, 0.43], [0.11, 0.51], [0.05, 0.55], [0.001, 0.56]].map(([x, y]) => new THREE.Vector2(x, y)), 24), this.material);
    torso.scale.z = 0.68; this.chest.add(torso);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.108, 22, 18), this.material); head.position.y = 0.69; head.scale.set(0.9, 1.14, 0.98); this.chest.add(head);
    const spine = [[0, 0], [0, 0.48], [0, 0.69]], bar = [[-0.19, 0.46], [0.19, 0.46]], pelvis = [[-0.1, 0], [0.1, 0]];
    for (const line of [spine, bar, pelvis]) this.chest.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(line.map(([x, y]) => new THREE.Vector3(x, y, 0))), this.boneMaterial));
    this.legs = [-1, 1].map((side) => {
      const thigh = this.#limb(this.hips, 0, side * 0.095, 0.072, 0.44), shin = this.#limb(thigh, -0.44, 0, 0.05, 0.42);
      const foot = new THREE.Mesh(capsule(0.036, 0.15), this.material); foot.rotation.x = Math.PI / 2; foot.position.set(0, -0.44, -0.06); shin.add(foot);
      return { thigh, shin, side };
    });
    this.arms = [-1, 1].map((side) => {
      const upper = this.#limb(this.chest, 0.45, side * 0.205, 0.044, 0.29), fore = this.#limb(upper, -0.29, 0, 0.036, 0.26);
      const hand = new THREE.Mesh(new THREE.SphereGeometry(0.042, 12, 10), this.material); hand.position.y = -0.3; fore.add(hand);
      upper.rotation.z = side * 0.09;
      return { upper, fore, side };
    });
  }

  #ring() {
    this.ringMaterial = new THREE.ShaderMaterial({
      uniforms: { uOpacity: { value: 0 }, uTime: { value: 0 }, uColor: { value: new THREE.Color('#3eff8a') } },
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `
        uniform float uOpacity; uniform float uTime; uniform vec3 uColor; varying vec2 vP;
        void main() {
          float r = length(vP), a = atan(vP.y, vP.x);
          float w = fwidth(r) * 1.4;
          float edge = smoothstep(0.97 - w, 0.97, r) * (1.0 - smoothstep(0.985, 0.985 + w, r));
          float dash = step(0.35, fract(a * 9.0 / 6.28318 + uTime * 0.06));
          float fill = (1.0 - smoothstep(0.0, 1.0, r)) * 0.05;
          float sweep = smoothstep(0.75, 1.0, fract(-a / 6.28318 + uTime * 0.22)) * step(r, 0.97) * 0.07;
          gl_FragColor = vec4(uColor * (edge * mix(0.35, 1.0, dash) + fill + sweep) * uOpacity, 1.0);
        }`,
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    });
    this.ring = new THREE.Mesh(new THREE.CircleGeometry(1, 72), this.ringMaterial);
    this.ring.rotation.x = -Math.PI / 2; this.ring.position.y = 0.03; this.group.add(this.ring);
  }

  /** @param at {x, y, z, radius, active, level, age} in scene metres; z is the floor height */
  set(at) {
    this.aim.set(at.x, at.height, at.y);
    if (!this.placed) { this.pos.copy(this.aim); this.placed = true; }
    this.target = at;
  }

  update(dt, time) {
    const t = this.target; if (!t) return;
    const ease = 1 - Math.exp(-dt * 1.5);
    const dx = (this.aim.x - this.pos.x) * ease, dz = (this.aim.z - this.pos.z) * ease;
    this.pos.x += dx; this.pos.z += dz; this.pos.y += (this.aim.y - this.pos.y) * ease;
    const speed = dt > 0 ? Math.hypot(dx, dz) / dt : 0;
    if (speed > 0.06) {
      const want = Math.atan2(dz, dx); let d = want - this.heading;
      d = Math.atan2(Math.sin(d), Math.cos(d)); this.heading += d * (1 - Math.exp(-dt * 4));
    }
    // Moving on the spot still shows as stepping, because movement is what was measured.
    const wantPace = t.active ? Math.max(Math.min(1, speed / 0.8), 0.22 + 0.5 * t.level) : 0;
    this.pace += (wantPace - this.pace) * (1 - Math.exp(-dt * 3));
    this.phase += dt * (1.6 + 4.6 * this.pace) * (this.pace > 0.03 ? 1 : 0);
    const visible = t.active ? 1 : Math.max(0.16, 0.5 - t.age / 60) * (t.age > 110 ? Math.max(0, (120 - t.age) / 10) : 1);
    this.shown += (visible - this.shown) * (1 - Math.exp(-dt * 2.5));
    this.rest += ((t.active ? 0 : 1) - this.rest) * (1 - Math.exp(-dt * 2));
    this.radius += (t.radius - this.radius) * (1 - Math.exp(-dt * 2));
    this.#pose(time);
    this.group.position.copy(this.pos);
    this.body.rotation.y = -this.heading - Math.PI / 2;
    this.ring.scale.setScalar(this.radius);
    this.material.uniforms.uTime.value = this.ringMaterial.uniforms.uTime.value = time;
    this.material.uniforms.uOpacity.value = this.shown;
    this.material.uniforms.uEdge.value.copy(BODY).lerp(REST, this.rest); this.material.uniforms.uCore.value.copy(CORE).multiplyScalar(1 - 0.75 * this.rest);
    this.boneMaterial.opacity = this.shown * 0.8; this.jointMaterial.opacity = this.shown * (1 - 0.7 * this.rest);
    this.ringMaterial.uniforms.uOpacity.value = this.shown * (1 - 0.55 * this.rest);
  }

  #pose(time) {
    const { phase, pace } = this, swing = 0.52 * pace;
    for (const { thigh, shin, side } of this.legs) {
      const p = phase + (side > 0 ? Math.PI : 0);
      thigh.rotation.x = Math.sin(p) * swing + 0.05 * pace;
      shin.rotation.x = -(0.04 + 0.95 * pace * Math.max(0, Math.cos(p)) ** 2);
    }
    for (const { upper, fore, side } of this.arms) {
      const p = phase + (side > 0 ? Math.PI : 0);
      upper.rotation.x = -Math.sin(p) * swing * 0.85 + 0.04;
      fore.rotation.x = 0.16 + 0.42 * pace + 0.18 * pace * -Math.sin(p);
    }
    this.hips.position.y = 0.93 - 0.022 * pace * (1 + Math.cos(phase * 2)) * 0.5 + Math.sin(time * 1.5) * 0.003;
    this.hips.rotation.y = Math.sin(phase) * 0.09 * pace; this.chest.rotation.y = -Math.sin(phase) * 0.16 * pace;
    this.chest.rotation.x = -0.05 * pace;
  }

  dispose() {
    this.group.traverse((o) => o.geometry?.dispose());
    for (const m of [this.material, this.boneMaterial, this.jointMaterial, this.ringMaterial]) m.dispose();
  }
}
