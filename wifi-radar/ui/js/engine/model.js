// What should each path read if someone moves at a given spot? The first guess
// comes from radio geometry and the drawn walls. The walk-through then corrects
// it room by room with what was really measured.

import { heightOf, BODY_HEIGHT, FLOOR_HEIGHT } from './plan.js';
import { QUANT } from './paths.js';

const WALL_DB = 4;                 // loss of one inner wall
const SCATTER = 3.0;               // dB² scale of energy scattered off a body
const SHADOW = 12;                 // dB² when a body crosses the direct line
const SHADOW_REACH = 0.2;          // metres of detour at which the shadow has faded
const GEOMETRY_TRUST = 0.6;        // share of the within-room pattern taken from geometry
const SPREAD_MOVING = 0.95;
const TYPICAL_QUIET = Math.log(0.4 + QUANT);

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, heightOf(a) - heightOf(b));

/** Expected extra variation (dB²) on a path when someone moves at point p. */
export function expectedVariation(plan, tx, rx, p, wallsDirect = plan.wallsBetween(tx, rx)) {
  const d = Math.max(1, dist(tx, rx));
  const d1 = Math.max(0.5, dist(tx, p)), d2 = Math.max(0.5, dist(p, rx));
  const extraWalls = Math.max(-1, plan.wallsBetween(tx, p) + plan.wallsBetween(p, rx) - wallsDirect);
  const scatter = (SCATTER * d * d) / (d1 * d1 * d2 * d2) * 10 ** ((-WALL_DB * extraWalls) / 10);
  const shadow = (SHADOW * Math.exp(-(d1 + d2 - d) / SHADOW_REACH)) / (1 + 0.5 * wallsDirect);
  return Math.min(40, scatter + shadow);
}

export class Model {
  /**
   * @param plan      Plan
   * @param router    {x, y, z, floor}
   * @param devices   placed devices [{id, x, y, z, floor}]
   * @param learned   {still: {[path]: {m,s}}, rooms: {[roomId]: {paths: {[path]: {m,s}}}}}
   */
  constructor(plan, router, devices, learned = {}) {
    this.plan = plan;
    this.paths = new Map();
    const rooms = learned.rooms || {};
    for (const dev of devices) {
      const quiet = learned.still?.[dev.id]?.m ?? TYPICAL_QUIET;
      const base = Math.exp(quiet);
      const walls = plan.wallsBetween(router, dev);
      const guess = new Float64Array(plan.size);
      for (let c = 0; c < plan.size; c++) {
        const p = { x: plan.x[c], y: plan.y[c], floor: plan.floor[c], z: BODY_HEIGHT };
        guess[c] = Math.log1p(expectedVariation(plan, router, dev, p, walls) / base);
      }
      this.paths.set(dev.id, this.#correct(dev.id, guess, rooms));
    }
  }

  #correct(id, guess, rooms) {
    const { plan } = this;
    const mean = new Float64Array(plan.size), spread = new Float64Array(plan.size);
    const offsets = [];
    const averages = plan.roomCells.map((cells) => cells.reduce((a, c) => a + guess[c], 0) / (cells.length || 1));
    plan.rooms.forEach((room, ri) => {
      const seen = rooms[room.id]?.paths?.[id];
      if (seen) offsets.push(seen.m - averages[ri]);
    });
    const shift = offsets.length ? offsets.reduce((a, b) => a + b, 0) / offsets.length : 0;
    plan.rooms.forEach((room, ri) => {
      const seen = rooms[room.id]?.paths?.[id];
      for (const c of plan.roomCells[ri]) {
        if (seen) {
          mean[c] = Math.max(0, seen.m + GEOMETRY_TRUST * (guess[c] - averages[ri]));
          spread[c] = Math.min(1.3, Math.max(0.5, seen.s));
        } else {
          mean[c] = Math.max(0, guess[c] + shift);
          spread[c] = Math.hypot(0.5, SPREAD_MOVING * (1 - Math.exp(-mean[c])));
        }
      }
    });
    return { mean, spread };
  }
}

/** Log-likelihood with a cap, so that one odd path cannot decide everything. */
export function fit(x, mean, spread) {
  const r = (x - mean) / spread;
  return -0.5 * Math.min(r * r, 9) - Math.log(spread);
}

/** Combined effect of independent movers: extra variations add up. */
export const combine = (a, b) => Math.log(Math.exp(a) + Math.exp(b) - 1);

export { FLOOR_HEIGHT };
