// Turns signal readings into "someone is moving about here". Every mover is a
// grid of chances over the floor plan plus the chance that they are not moving
// at all. The grid spreads at walking speed between readings and sharpens with
// each reading. One extra grid always runs silently: it asks whether the
// movers found so far fail to explain the readings, and only then is another
// figure shown.

import { Plan } from './plan.js';
import { Path } from './paths.js';
import { Model, fit, combine } from './model.js';

export const TICK_MS = 500;
/** Filter settings. Chosen on pretend homes and checked on real recordings (see test/). */
export const TUNE = {
  appear: [0.03, 0.1],            // chance per second that a first / further mover starts
  vanish: 0.10,
  spreadStep: 0.55,               // share of a cell's chance that moves to neighbours per tick
  keepApart: 2.5,                 // metres between two separate movers
  showAt: [0.65, 0.7],            // chance needed to show a first / further mover
  showAfter: [500, 4000],
  hideAt: 0.3,
  weight: 2.2,                    // how much each new look counts
};
const REMEMBER_MS = 120_000;      // how long "last seen here" stays on screen
const START_MS = 10_000;
const RING = 1.5;                 // the true spot lies inside the ring about four times in five

// The raw share is too sure of itself. Measured on pretend homes: raw value and
// how often the room was really right.
const HONEST = [[0, 0], [0.35, 0.18], [0.45, 0.32], [0.55, 0.43], [0.65, 0.55], [0.75, 0.62], [0.85, 0.68], [0.95, 0.86], [1, 0.93]];
export function honest(share) {
  const i = Math.max(1, HONEST.findIndex(([raw]) => raw >= share));
  const [[a, u], [b, v]] = [HONEST[i - 1], HONEST[i]];
  return u + ((share - a) / (b - a)) * (v - u);
}

class Mover {
  constructor(size, id) {
    this.id = id;
    this.p = new Float64Array(size);
    this.none = 1;
    this.shown = false;
    this.since = null; this.lastSeen = null; this.aboveSince = null;
    this.room = -1;
  }
  get chance() { return 1 - this.none; }
}

export class Radar {
  constructor(home, options = {}) {
    this.options = { maxMovers: 3, sensitivity: 0, ...options };
    this.paths = new Map();
    this.ids = 0;
    this.clock = null;
    this.setHome(home);
  }

  setHome(home) {
    this.home = home;
    this.plan = new Plan(home);
    this.placed = (home.devices || []).filter((d) => Number.isFinite(d.x) && Number.isFinite(d.y));
    this.model = home.router && this.placed.length && this.plan.size
      ? new Model(this.plan, home.router, this.placed, home.learned || {}) : null;
    for (const d of this.placed) this.path(d.id).setLearned(home.learned?.still?.[d.id]);
    this.movers = []; this.spare = this.#mover();
    this.scratch = new Float64Array(this.plan.size);
  }

  #mover() { return new Mover(this.plan.size, ++this.ids); }

  path(id) {
    let p = this.paths.get(id);
    if (!p) this.paths.set(id, p = new Path(id));
    return p;
  }

  push(readings) {
    for (const r of readings) if (this.path(r.id).push(r.t, r.rssi)) this.firstAt ??= r.t;
  }

  /** How unusual each placed path is right now, compared with its own quiet level. */
  activity(now) {
    const out = [];
    for (const d of this.placed) {
      const path = this.path(d.id);
      const look = path.look(now);
      path.watch(now, look);
      const quiet = path.quiet();
      if (!look || !quiet) { out.push({ id: d.id, rssi: path.last ?? null, fresh: false, x: 0, trust: 0, spread: 1, variation: 0 }); continue; }
      out.push({
        id: d.id, rssi: path.last, fresh: true, trust: look.trust, span: look.span,
        x: look.log - quiet.m + this.options.sensitivity * 0.5, spread: quiet.s, variation: look.variation,
      });
    }
    return out;
  }

  step(now) {
    const seconds = this.clock === null ? TICK_MS / 1000 : Math.min(2, Math.max(0.05, (now - this.clock) / 1000));
    this.clock = now;
    const seen = this.activity(now);
    const usable = seen.filter((s) => s.fresh && s.trust > 0);
    if (!usable.length || !this.model) return this.#frame(now, usable.length ? 'learning' : 'nodata', seen);
    if (now - this.firstAt < START_MS) return this.#frame(now, 'learning', seen);

    const all = [...this.movers, this.spare];
    const centres = all.map((m) => (m.shown ? this.#centre(m) : null));
    all.forEach((m, i) => {
      const others = usable.map((s) => {
        let mu = 0;
        all.forEach((o, j) => {
          if (j === i || !centres[j] || (m.shown && !o.shown)) return;
          const around = this.#expect(o, s.id);
          mu = combine(mu, around * o.chance);
        });
        return mu;
      });
      this.#predict(m, seconds, this.movers.length && !m.shown ? 1 : 0, centres.filter((c, j) => c && j !== i));
      this.#update(m, usable, others, seconds);
    });
    this.#manage(now, usable.length);
    return this.#frame(now, this.movers.some((m) => m.chance > 0.5) ? 'moving' : 'quiet', seen);
  }

  /** Path effect expected from a mover, averaged over where it may be. */
  #expect(m, id) {
    const { mean } = this.model.paths.get(id);
    let sum = 0, mass = 0;
    for (let c = 0; c < m.p.length; c++) { sum += m.p[c] * mean[c]; mass += m.p[c]; }
    return mass > 0 ? sum / mass : 0;
  }

  #predict(m, seconds, rank, apart) {
    const { plan, scratch } = this;
    const born = m.none * (1 - Math.exp(-TUNE.appear[rank] * seconds));
    const gone = 1 - Math.exp(-TUNE.vanish * seconds);
    const move = Math.min(0.8, TUNE.spreadStep * (seconds / 0.5));
    scratch.fill(born / plan.size);
    for (let c = 0; c < plan.size; c++) {
      const stay = m.p[c] * (1 - gone);
      if (stay < 1e-12) continue;
      let total = 0;
      for (const [, w] of plan.next[c]) total += w;
      // Divide by the open-floor total so that a closed wall keeps people in
      // instead of pushing them through the nearest gap.
      const scale = move / Math.max(6.4, total);
      let moved = 0;
      for (const [n, w] of plan.next[c]) { const q = stay * w * scale; scratch[n] += q; moved += q; }
      scratch[c] += stay - moved;
    }
    m.none = m.none - born + gone * (1 - m.none);
    if (apart.length) {
      for (let c = 0; c < plan.size; c++) {
        for (const a of apart) {
          if (a.floor === plan.floor[c] && Math.hypot(a.x - plan.x[c], a.y - plan.y[c]) < TUNE.keepApart) { m.none += scratch[c]; scratch[c] = 0; break; }
        }
      }
    }
    [m.p, this.scratch] = [scratch, m.p];
  }

  #update(m, usable, others, seconds) {
    const { plan } = this;
    const scores = new Float64Array(plan.size);
    let quiet = 0;
    usable.forEach((s, i) => {
      // Neighbouring looks share most of their readings, and paths share a
      // router, so each look counts for less than a fully new one.
      const weight = s.trust * Math.min(0.5, (seconds * 1000 * TUNE.weight) / s.span);
      const { mean, spread } = this.model.paths.get(s.id);
      const base = others[i];
      quiet += weight * fit(s.x, base, base > 0 ? Math.hypot(s.spread, 0.6) : s.spread);
      for (let c = 0; c < plan.size; c++) scores[c] += weight * fit(s.x, base > 0 ? combine(base, mean[c]) : mean[c], spread[c]);
    });
    let best = quiet;
    for (const v of scores) if (v > best) best = v;
    let total = m.none *= Math.exp(quiet - best);
    for (let c = 0; c < plan.size; c++) total += m.p[c] *= Math.exp(scores[c] - best);
    m.none /= total;
    for (let c = 0; c < plan.size; c++) m.p[c] /= total;
  }

  #manage(now, pathCount) {
    const limit = Math.min(this.options.maxMovers, pathCount >= 7 ? 3 : pathCount >= 4 ? 2 : 1);
    for (const m of this.movers) {
      if (m.chance >= 0.5) { m.lastSeen = now; m.shown = true; m.lost = null; } else if (m.chance < TUNE.hideAt) m.lost ??= now;
    }
    const first = this.movers.every((m) => !this.#active(m));
    const rank = first ? 0 : 1;
    const active = this.movers.filter((m) => this.#active(m)).length;
    if (this.spare.chance >= TUNE.showAt[rank] && active < limit) {
      this.spare.aboveSince ??= now;
      if (now - this.spare.aboveSince >= TUNE.showAfter[rank]) this.#promote(now);
    } else this.spare.aboveSince = null;
    this.movers = this.movers.filter((m) => this.#active(m) || (now - m.lastSeen < REMEMBER_MS && !m.replaced));
  }

  #active(m) { return m.lost === null || m.lost === undefined; }

  #promote(now) {
    const fresh = this.spare;
    const at = this.#centre(fresh);
    // Someone who stood still and walks on keeps their figure.
    const resting = this.movers.filter((m) => !this.#active(m))
      .map((m) => ({ m, c: m.rest || m.at })).filter((o) => o.c && o.c.floor === at.floor)
      .sort((a, b) => Math.hypot(a.c.x - at.x, a.c.y - at.y) - Math.hypot(b.c.x - at.x, b.c.y - at.y))[0];
    if (resting) { resting.m.replaced = true; fresh.id = resting.m.id; }
    fresh.shown = true; fresh.since = now; fresh.lastSeen = now; fresh.lost = null;
    this.movers = this.movers.filter((m) => !m.replaced);
    this.movers.push(fresh);
    this.spare = this.#mover();
  }

  /** Most likely room, the centre of the estimate inside it, and its radius. */
  #centre(m) {
    const { plan } = this;
    const mass = new Float64Array(plan.rooms.length);
    let total = 0;
    for (let c = 0; c < plan.size; c++) { mass[plan.room[c]] += m.p[c]; total += m.p[c]; }
    if (total <= 0) return m.at || null;
    let best = m.room;
    mass.forEach((v, i) => { if (best < 0 || v > mass[best] + (i === best ? 0 : 0.08 * total)) best = i; });
    m.room = best;
    let x = 0, y = 0;
    for (const c of plan.roomCells[best]) { x += m.p[c] * plan.x[c]; y += m.p[c] * plan.y[c]; }
    x /= mass[best] || 1; y /= mass[best] || 1;
    const floor = plan.rooms[best].floor || 0;
    let spread = 0;
    for (let c = 0; c < plan.size; c++) spread += m.p[c] * ((plan.x[c] - x) ** 2 + (plan.y[c] - y) ** 2 + (plan.floor[c] === floor ? 0 : 9));
    m.at = { x, y, floor, room: plan.rooms[best].id, certainty: honest(mass[best] / total), radius: RING * Math.sqrt(spread / total) };
    return m.at;
  }

  #frame(now, state, seen) {
    const { plan } = this;
    const live = state === 'moving' || state === 'quiet';
    const cells = new Float32Array(plan.size);
    const rooms = Object.fromEntries(plan.rooms.map((r) => [r.id, 0]));
    const strongest = seen.filter((s) => s.fresh).map((s) => s.x).sort((a, b) => b - a).slice(0, 3);
    const level = live && strongest.length
      ? Math.max(0, Math.min(1, (strongest.reduce((a, b) => a + b, 0) / strongest.length - 0.6) / 3)) : 0;
    const tracks = [];
    for (const m of this.movers) {
      const active = live && this.#active(m);
      // Once movement stops the estimate spreads out, so a resting figure keeps
      // the last spot where it was seen for certain.
      if (active) { this.#centre(m); if (m.chance >= 0.5 || !m.rest) m.rest = m.at; }
      const at = active ? m.at : m.rest;
      if (!at) continue;
      tracks.push({ id: m.id, ...at, active, chance: active ? m.chance : 0, since: m.since, lastSeen: m.lastSeen, level: active ? level : 0 });
      if (!active) continue;
      for (let c = 0; c < plan.size; c++) cells[c] += m.p[c];
      for (const r of plan.rooms) {
        let sum = 0;
        for (const c of plan.roomCells[plan.rooms.indexOf(r)]) sum += m.p[c];
        rooms[r.id] = Math.max(rooms[r.id], sum);
      }
    }
    const paths = seen.map((s) => ({
      id: s.id, rssi: s.rssi, variation: s.variation, fresh: s.fresh, frozen: s.fresh && s.trust < 0.5,
      activity: s.fresh ? Math.max(0, Math.min(1, (s.x - 2 * s.spread * 0.5) / 2.5)) : 0,
    }));
    return { t: now, state, level, tracks, cells, rooms, paths };
  }
}
