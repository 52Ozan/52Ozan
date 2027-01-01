// The demo: a pretend home whose readings go through the same engine as real
// ones. Its clock is real time.

import { Plan } from '../engine/plan.js';
import { PretendHome, Walker } from '../sim/physics.js';

export const SCENES = {
  one: { name: 'One person', people: [{ seed: 36, rest: [2, 6] }] },
  two: { name: 'Two people', people: [{ seed: 2, rest: [2, 6] }, { seed: 39, rest: [2, 6] }] },
  pet: { name: 'A dog', people: [{ seed: 1, size: 0.45, speed: 1.2, rest: [2, 6] }] },
  empty: { name: 'Nobody home', people: [] },
};
const WARM_UP = 45_000;
export const WORLD_SEED = 31;

export class DemoSource {
  kind = 'demo';
  constructor(home, scene = 'one', clock = () => performance.now()) {
    this.home = home; this.clock = clock; this.speed = 1;
    this.sim = new PretendHome(home, { seed: WORLD_SEED });
    this.setScene(scene);
    this.simNow = 0; this.wall = clock();
  }
  setScene(scene) {
    this.scene = scene; const plan = new Plan(this.home);
    this.sim.walkers = plan.size ? SCENES[scene].people.map(({ seed, ...o }) => new Walker(plan, seed, o)) : [];
  }
  /** Walks one room only, for trying the walk-through in the demo. */
  walkIn(roomIndex) {
    const plan = new Plan(this.home);
    this.sim.walkers = roomIndex === null ? [] : [new Walker(plan, 900 + roomIndex, { stayIn: roomIndex, rest: [0, 0.3] })];
  }
  /** The minute before the demo opens, so that it starts with a picture. */
  * warmUp(step = 500) {
    while (this.simNow < WARM_UP) { this.simNow += step; yield { now: this.simNow, readings: this.sim.advance(this.simNow) }; }
    this.wall = this.clock();
  }
  take() {
    const wall = this.clock(), chunks = [];
    // After a pause (hidden tab) carry on from where it stopped.
    let left = Math.min(1500, wall - this.wall) * this.speed;
    this.wall = wall;
    while (left > 1) {
      const step = Math.min(500, left); left -= step; this.simNow += step;
      chunks.push({ now: this.simNow, readings: this.sim.advance(this.simNow) });
    }
    return chunks;
  }
  stations() { return this.home.devices.map((d) => ({ id: d.id, name: d.name, kind: d.kind, rssi: this.sim.world.paths.has(d.id) ? null : undefined })); }
  truth() { return this.sim.walkers.map((w) => ({ x: w.x, y: w.y, floor: w.floor, size: w.size, moving: w.moving, room: w.room })); }
  status() { return { ok: true }; }
  stop() {}
}
