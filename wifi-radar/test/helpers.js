import { Radar, TICK_MS } from '../ui/js/engine/radar.js';
import { StillRecorder, RoomRecorder, selfTest, layoutKey } from '../ui/js/engine/learn.js';
import { PretendHome, Walker } from '../ui/js/sim/physics.js';
import { Plan } from '../ui/js/engine/plan.js';

/** Does the walk-through in a pretend home and returns the home with what it learned. */
export function walkThrough(home, { seed = 11, still = 40, perRoom = 60, routerEvery = 500 } = {}) {
  const plan = new Plan(home);
  const radar = new Radar(home);
  const sim = new PretendHome(home, { seed, routerEvery });
  let t = 0;
  const run = (seconds, rec, skip = 6) => {
    const end = t + seconds * 1000, from = t + skip * 1000;
    while (t < end) { t += TICK_MS; radar.push(sim.advance(t)); if (t >= from) rec.tick(t); }
  };
  const stillRec = new StillRecorder(radar);
  run(still, stillRec);
  const quiet = stillRec.result();
  const rooms = {}, rows = {};
  home.rooms.forEach((r, i) => {
    sim.walkers = [new Walker(plan, seed * 31 + i, { stayIn: i, rest: [0, 0.3] })];
    const rec = new RoomRecorder(radar, quiet);
    run(perRoom, rec);
    const res = rec.result();
    rooms[r.id] = { paths: res.paths }; rows[r.id] = res.rows;
  });
  return { home: { ...home, learned: { still: quiet, rooms, layout: layoutKey(home) } }, test: selfTest(rows), sim };
}

/** Plays a pretend home through the engine and scores it against the truth. */
export function score(home, { seed = 5, minutes = 8, walkers = 1, routerEvery = 500, world = 11, options, noise, lag = 2500 } = {}) {
  const plan = new Plan(home);
  const people = Array.from({ length: walkers }, (_, i) => new Walker(plan, seed * 77 + i));
  const sim = new PretendHome(home, { seed: world, walkers: people, routerEvery, noise });
  const radar = new Radar(home, options);
  const out = { movingTicks: 0, shownWhileMoving: 0, stillTicks: 0, shownWhileStill: 0, rightRoom: 0, located: 0, errors: [], counts: {}, both: 0, bothShown: 0, single: 0, extraShown: 0 };
  const recent = [], past = [];
  for (let t = TICK_MS; t <= minutes * 60_000; t += TICK_MS) {
    radar.push(sim.advance(t));
    const f = radar.step(t);
    recent.push(people.some((p) => p.moving)); if (recent.length > 12) recent.shift();
    past.push(people.map((p) => ({ x: p.x, y: p.y, room: p.room, moving: p.moving })));
    if (past.length > lag / TICK_MS + 1) past.shift();
    if (t < 30_000) continue;
    const active = f.tracks.filter((k) => k.active);
    out.counts[active.length] = (out.counts[active.length] || 0) + 1;
    const then = past[0].filter((p) => p.moving);
    if (then.length === 2 && then[0].room !== then[1].room) { out.both++; if (active.length >= 2) out.bothShown++; }
    if (past.every((p) => p.filter((q) => q.moving).length <= 1)) { out.single++; if (active.length >= 2) out.extraShown++; }
    if (recent.slice(-6).every(Boolean)) {
      out.movingTicks++;
      if (active.length) out.shownWhileMoving++;
    } else if (recent.every((v) => !v)) {
      out.stillTicks++;
      if (active.length) out.shownWhileStill++;
    }
    // The picture runs a little behind, so compare with where people were then.
    for (const was of past[0]) {
      if (!active.length || !was.moving) continue;
      const near = active.map((k) => ({ k, d: Math.hypot(k.x - was.x, k.y - was.y) })).sort((a, b) => a.d - b.d)[0];
      out.located++;
      if (near.k.room === was.room) out.rightRoom++;
      out.errors.push(near.d);
    }
  }
  out.errors.sort((a, b) => a - b);
  return {
    detected: out.shownWhileMoving / (out.movingTicks || 1),
    falseAlarm: out.shownWhileStill / (out.stillTicks || 1),
    rightRoom: out.rightRoom / (out.located || 1),
    medianError: out.errors[out.errors.length >> 1],
    bothShown: out.bothShown / (out.both || 1), extraShown: out.extraShown / (out.single || 1),
    counts: out.counts, stillTicks: out.stillTicks, movingTicks: out.movingTicks,
  };
}
