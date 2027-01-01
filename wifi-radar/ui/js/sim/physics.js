// A pretend home for the demo and the tests. Radio waves are summed as waves:
// the direct line, a few wall reflections, and what bounces off moving bodies.
// Nothing here is shared with the engine's own model, so the demo is a fair
// trial of the method rather than an echo of it.

import { Plan, heightOf } from '../engine/plan.js';

const TAU = Math.PI * 2;

export function seeded(seed) {
  let s = seed >>> 0;
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), s | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  next.normal = () => Math.sqrt(-2 * Math.log(next() || 1e-9)) * Math.cos(TAU * next());
  return next;
}

const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, heightOf(a) - heightOf(b));

export class RadioWorld {
  constructor(home, seed = 1, { noise = 0.7, wallDb = 5 } = {}) {
    this.home = home; this.plan = new Plan(home);
    this.random = seeded(seed); this.noise = noise; this.wallDb = wallDb;
    this.paths = new Map(home.devices.map((d) => [d.id, this.#path(d)]));
  }

  #loss(a, b) { return 10 ** ((-this.wallDb * this.plan.wallsBetween(a, b)) / 20); }

  #path(dev) {
    const { router, rooms } = this.home;
    const rnd = this.random;
    const wave = dev.band === 2 ? 0.123 : 0.056;
    const d = Math.max(0.5, far(router, dev));
    const rays = [{ via: null, amp: this.#loss(router, dev) / d, len: d, phase: rnd() * TAU }];
    for (let i = 0; i < 7; i++) {
      const r = rooms[Math.floor(rnd() * rooms.length)];
      const side = Math.floor(rnd() * 4);
      const via = {
        x: side === 0 ? r.x : side === 1 ? r.x + r.w : r.x + rnd() * r.w,
        y: side === 2 ? r.y : side === 3 ? r.y + r.d : r.y + rnd() * r.d,
        z: 0.5 + rnd() * 1.6, floor: r.floor || 0,
      };
      const len = far(router, via) + far(via, dev);
      const amp = (0.25 + rnd() * 0.45) * this.#loss(router, via) * this.#loss(via, dev) / len;
      rays.push({ via, amp, len, phase: rnd() * TAU });
    }
    return { dev, wave, rays, drift: 0, level: -18 - rnd() * 6, at: null };
  }

  /** Signal at a device (dBm, whole numbers like a real router) with people at `bodies`. */
  rssi(id, t, bodies) {
    const p = this.paths.get(id);
    const { router } = this.home;
    let re = 0, im = 0;
    const add = (amp, len, phase) => { const a = (TAU * len) / p.wave + phase; re += amp * Math.cos(a); im += amp * Math.sin(a); };
    for (const ray of p.rays) {
      let amp = ray.amp;
      for (const b of bodies) {
        const legs = ray.via ? [[router, ray.via], [ray.via, p.dev]] : [[router, p.dev]];
        for (const [u, v] of legs) {
          const detour = far(u, b) + far(b, v) - far(u, v);
          amp *= 1 - 0.62 * Math.exp(-detour / 0.09);
        }
      }
      add(amp, ray.len, ray.phase);
    }
    for (const b of bodies) {
      for (const part of b.parts) {
        const d1 = Math.max(0.35, far(router, part)), d2 = Math.max(0.35, far(part, p.dev));
        add((part.size * this.#loss(router, part) * this.#loss(part, p.dev)) / (d1 * d2), d1 + d2, part.phase);
      }
    }
    if (p.at === null || t - p.at > 1000) { p.drift = Math.max(-1, Math.min(1, p.drift + this.random.normal() * 0.04)); p.at = t; }
    const db = p.level + 20 * Math.log10(Math.hypot(re, im) + 1e-7) + p.drift + this.random.normal() * this.noise;
    return Math.max(-95, Math.min(-18, Math.round(db)));
  }
}

/** Someone who wanders from room to room through doors and sometimes rests. */
export class Walker {
  constructor(plan, seed, { size = 1, speed = 0.9, room = null, stayIn = null, rest = [4, 14], roam = 0.3 } = {}) {
    this.plan = plan; this.random = seeded(seed); this.size = size; this.speed = speed; this.rest = rest;
    this.stayIn = stayIn; this.roam = roam;
    const start = stayIn ?? room ?? Math.floor(this.random() * plan.rooms.length);
    const at = this.#spot(start);
    Object.assign(this, { x: at.x, y: at.y, floor: at.floor, heading: 0, route: [], restUntil: 0, moving: false, t: null, walked: 0 });
    this.phases = [0, 1, 2].map(() => this.random() * TAU);
  }

  get room() {
    const c = this.plan.nearestCell(this.x, this.y, this.floor);
    return this.plan.rooms[this.plan.room[c]].id;
  }

  #spot(ri) {
    const r = this.plan.rooms[ri];
    const pad = Math.min(0.5, r.w / 3, r.d / 3);
    return { x: r.x + pad + this.random() * (r.w - 2 * pad), y: r.y + pad + this.random() * (r.d - 2 * pad), floor: r.floor || 0 };
  }

  #routeTo(target) {
    const { plan } = this;
    const from = plan.nearestCell(this.x, this.y, this.floor), to = plan.nearestCell(target.x, target.y, target.floor);
    const back = new Map([[from, -1]]);
    let edge = [from];
    while (edge.length && !back.has(to)) {
      const nextEdge = [];
      for (const c of edge) for (const [n, w] of plan.next[c]) if (w >= 0.5 && !back.has(n)) { back.set(n, c); nextEdge.push(n); }
      edge = nextEdge;
    }
    if (!back.has(to)) return null;
    const cells = [];
    for (let c = to; c !== -1; c = back.get(c)) cells.unshift(c);
    return [...cells.slice(1, -1).map((c) => plan.point(c)), target];
  }

  step(t) {
    const dt = this.t === null ? 0 : Math.min(0.5, (t - this.t) / 1000);
    this.t = t;
    if (!this.route.length && t >= this.restUntil) {
      const here = this.plan.room[this.plan.nearestCell(this.x, this.y, this.floor)];
      const ri = this.stayIn ?? (this.random() < this.roam ? Math.floor(this.random() * this.plan.rooms.length) : here);
      this.route = this.#routeTo(this.#spot(ri)) || [];
    }
    this.moving = this.route.length > 0;
    let left = this.speed * dt;
    while (left > 0 && this.route.length) {
      const g = this.route[0];
      const d = Math.hypot(g.x - this.x, g.y - this.y);
      if (d > 0.01) this.heading = Math.atan2(g.y - this.y, g.x - this.x);
      if (d <= left) { this.x = g.x; this.y = g.y; this.floor = g.floor; left -= d; this.walked += d; this.route.shift(); } else {
        this.x += ((g.x - this.x) / d) * left; this.y += ((g.y - this.y) / d) * left; this.walked += left; left = 0;
      }
    }
    if (this.moving && !this.route.length && this.random() < 0.35) this.restUntil = t + (this.rest[0] + this.random() * (this.rest[1] - this.rest[0])) * 1000;
    return this.body(t);
  }

  body(t) {
    const swing = this.moving ? Math.sin(this.walked * 4.2) * 0.28 : 0;
    const sway = this.moving ? 0 : Math.sin(t / 1900 + this.phases[0]) * 0.004;
    const hx = Math.cos(this.heading), hy = Math.sin(this.heading);
    const part = (ahead, side, z, size, i) => ({
      x: this.x + hx * (ahead + sway) - hy * side, y: this.y + hy * (ahead + sway) + hx * side, z: z * Math.sqrt(this.size), floor: this.floor,
      size: size * this.size, phase: this.phases[i],
    });
    return { x: this.x, y: this.y, z: 1.1 * Math.sqrt(this.size), floor: this.floor, parts: [part(0, 0, 1.15, 0.2, 0), part(swing, 0.1, 0.5, 0.1, 1), part(-swing, -0.1, 0.5, 0.1, 2)] };
  }
}

/** Runs a home forward in time and hands out readings at realistic moments. */
export class PretendHome {
  constructor(home, { seed = 1, walkers = [], start = 0, routerEvery = 500, selfEvery = 100, noise } = {}) {
    this.home = home; this.world = new RadioWorld(home, seed, { noise }); this.walkers = walkers; this.t = start;
    this.every = (id) => (id === 'self' ? selfEvery : routerEvery);
    this.due = new Map(home.devices.map((d, i) => [d.id, start + i * 7]));
  }
  advance(until, step = 50) {
    const readings = [];
    for (; this.t < until; this.t += step) {
      const bodies = this.walkers.map((w) => w.step(this.t));
      for (const [id, due] of this.due) {
        if (this.t < due) continue;
        readings.push({ t: this.t, id, rssi: this.world.rssi(id, this.t, bodies) });
        this.due.set(id, due + this.every(id));
      }
    }
    return readings;
  }
}
