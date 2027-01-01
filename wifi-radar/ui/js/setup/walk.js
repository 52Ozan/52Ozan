// The guided walk-through: hold still, then walk about in every room.
// Driven by the clock of the readings, so the demo can run it faster.

import { Radar } from '../engine/radar.js';
import { StillRecorder, RoomRecorder, selfTest, layoutKey } from '../engine/learn.js';

export const TIMES = { ready: 10, still: 45, move: 8, walk: 60 };
const SETTLE_MS = 6000; // looks reach this far back, so the first seconds mix two situations

export class Walk {
  /** @param on {phase(phase), tick(left, phase), done(result), failed(text)} */
  constructor(home, on, times = TIMES) {
    this.home = home; this.on = on; this.still = null; this.rows = {}; this.rooms = {}; this.i = -1;
    this.phases = [{ kind: 'ready', s: times.ready }, { kind: 'still', s: times.still }, ...home.rooms.flatMap((room) => [{ kind: 'move', room, s: times.move }, { kind: 'walk', room, s: times.walk }])];
    this.total = this.phases.reduce((a, p) => a + p.s, 0);
  }

  /** Called after new readings went into the radar. */
  step(now, radar) {
    if (this.over) return;
    if (this.until === undefined || now >= this.until) { if (this.i >= 0) this.#finish(); if (this.over || !this.#next(now, radar)) return; }
    const p = this.phases[this.i];
    if (now - this.from >= SETTLE_MS || p.s < 15) this.recorder?.tick(now);
    this.on.tick?.(Math.max(0, (this.until - now) / 1000), p);
  }

  #next(now, radar) {
    this.i++; const p = this.phases[this.i];
    if (!p) { this.#end(); return false; }
    this.from = now; this.until = now + p.s * 1000;
    this.recorder = p.kind === 'still' ? new StillRecorder(radar) : p.kind === 'walk' ? new RoomRecorder(radar, this.still) : null;
    this.on.phase?.(p, this.phases.slice(this.i + 1)); return true;
  }

  #finish() {
    const p = this.phases[this.i];
    if (p.kind === 'still') {
      this.still = this.recorder.result();
      if (!Object.keys(this.still).length) this.#fail('No signal came in while everyone was still. Check that the placed devices are switched on.');
    } else if (p.kind === 'walk') { const r = this.recorder.result(); this.rooms[p.room.id] = { paths: r.paths }; this.rows[p.room.id] = r.rows; }
  }
  #fail(text) { this.over = true; this.on.failed?.(text); }
  #end() {
    this.over = true; const test = selfTest(this.rows);
    this.on.done?.({ still: this.still, rooms: this.rooms, layout: layoutKey(this.home), test: { overall: test.overall, rooms: test.rooms, confused: test.confused, looks: test.looks } });
  }
  stop() { this.over = true; }
}
export { Radar };
